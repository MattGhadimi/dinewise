/* =================================================================
   DineWise - Frontend Application
   Vanilla JS SPA that consumes the Flask backend.
   ================================================================= */

const API = "/api";       // Same origin — Flask serves both
const DEMO_USER_ID = 1;

// In-memory wishlist set so cards can show the saved state without
// hitting the API on every render
let wishlistSet = new Set();

// =================================================================
// HELPERS
// =================================================================

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function toast(message, type = "default") {
    const el = $("#toast");
    el.textContent = message;
    el.className = `toast visible ${type}`;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("visible"), 2400);
}

function debounce(fn, ms = 250) {
    let t;
    return (...args) => {
        clearTimeout(t);
        t = setTimeout(() => fn(...args), ms);
    };
}

async function api(path, options = {}) {
    const res = await fetch(`${API}${path}`, {
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    const data = await res.json();
    if (!res.ok) {
        throw new Error(data.message || `HTTP ${res.status}`);
    }
    return data;
}

function escapeHtml(str) {
    if (str == null) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

// =================================================================
// VIEW SWITCHING
// =================================================================

function switchView(name) {
    $$(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.view === name));
    $$(".view").forEach(v => v.classList.toggle("active", v.id === `view-${name}`));

    // Lazy-load data when each view is first opened
    if (name === "wishlist")      loadWishlist();
    if (name === "notifications") loadNotifications();
}

$$(".nav-btn").forEach(btn => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
});

// =================================================================
// CARD RENDERING (shared between Discover, Locator, Wishlist)
// =================================================================

function renderCard(biz, opts = {}) {
    const isInWishlist = wishlistSet.has(biz.id);
    const distance = biz.distance_label
        ? `<div class="card-distance">${biz.distance_label}</div>` : "";

    const openTag = biz.is_closed === undefined ? ""
        : biz.is_closed
            ? `<span class="open-tag closed-tag">Closed</span>`
            : `<span class="open-tag">Open now</span>`;

    const address = Array.isArray(biz.address)
        ? biz.address.join(", ")
        : (biz.address || "Address unavailable");

    const categories = (biz.categories || []).join(" · ");
    const price = biz.price && biz.price !== "N/A" ? biz.price : "—";

    return `
    <div class="card" data-id="${escapeHtml(biz.id)}">
        <div class="card-image" style="background-image: url('${escapeHtml(biz.image_url || "")}')">
            ${distance}
        </div>
        <div class="card-body">
            <div class="card-name">${escapeHtml(biz.name)}</div>
            <div class="card-meta">
                ${biz.rating ? `<span class="rating">${biz.rating}</span>` : ""}
                ${biz.review_count ? `<span>${biz.review_count.toLocaleString()} reviews</span>` : ""}
                <span class="dot">·</span>
                <span class="price">${escapeHtml(price)}</span>
                ${openTag}
            </div>
            ${categories ? `<div class="card-categories">${escapeHtml(categories)}</div>` : ""}
            <div class="card-address">${escapeHtml(address)}</div>
        </div>
        <div class="card-actions">
            <button class="card-action btn-view" data-id="${escapeHtml(biz.id)}">View details</button>
            <button class="card-action btn-save ${isInWishlist ? "saved" : ""}" data-id="${escapeHtml(biz.id)}">
                ${isInWishlist ? "★ Saved" : "☆ Save"}
            </button>
            ${opts.removable ? `<button class="card-action btn-remove" data-id="${escapeHtml(biz.id)}">Remove</button>` : ""}
        </div>
    </div>`;
}

function attachCardListeners(container) {
    container.addEventListener("click", async (e) => {
        const view = e.target.closest(".btn-view");
        const save = e.target.closest(".btn-save");
        const remove = e.target.closest(".btn-remove");

        if (view) {
            const id = view.dataset.id;
            await openDetailModal(id);
        } else if (save) {
            const id = save.dataset.id;
            if (wishlistSet.has(id)) {
                await removeFromWishlist(id);
            } else {
                await addToWishlist(id);
            }
            // Re-render the button state without a full reload
            save.classList.toggle("saved", wishlistSet.has(id));
            save.textContent = wishlistSet.has(id) ? "★ Saved" : "☆ Save";
        } else if (remove) {
            const id = remove.dataset.id;
            await removeFromWishlist(id);
            loadWishlist();
        }
    });
}

// =================================================================
// 1. DISCOVER (search)
// =================================================================

async function runSearch() {
    const term     = $("#search-term").value.trim() || "pizza";
    const location = $("#search-location").value.trim() || "New York City";
    const price    = $("#search-price").value;
    const sort_by  = $("#search-sort").value;

    const grid = $("#results-grid");
    const meta = $("#results-meta");

    grid.innerHTML = `
        <div class="loading-skeleton"></div>
        <div class="loading-skeleton"></div>
        <div class="loading-skeleton"></div>`;
    meta.textContent = "Searching live Yelp data…";

    try {
        const params = new URLSearchParams({ term, location, sort_by, limit: 12 });
        if (price) params.set("price", price);

        const data = await api(`/search?${params}`);
        const results = data.results || [];

        meta.textContent = `${results.length} result${results.length === 1 ? "" : "s"} for "${term}" in ${location}`
            + (data.metadata.total ? ` · ${data.metadata.total.toLocaleString()} total available` : "");

        if (results.length === 0) {
            grid.innerHTML = `<div class="empty-state"><p>No restaurants found. Try a different search.</p></div>`;
            return;
        }

        grid.innerHTML = results.map(b => renderCard(b)).join("");
    } catch (err) {
        meta.textContent = "";
        grid.innerHTML = `<div class="empty-state"><p>Error: ${escapeHtml(err.message)}</p></div>`;
        toast("Search failed: " + err.message, "error");
    }
}

$("#search-btn").addEventListener("click", runSearch);
$("#search-term").addEventListener("keydown", e => { if (e.key === "Enter") runSearch(); });
$("#search-location").addEventListener("keydown", e => { if (e.key === "Enter") runSearch(); });

attachCardListeners($("#results-grid"));

// =================================================================
// AUTOCOMPLETE
// =================================================================

const acDropdown = $("#autocomplete-dropdown");
const acInput    = $("#search-term");

const runAutocomplete = debounce(async () => {
    const text = acInput.value.trim();
    if (text.length < 2) {
        acDropdown.classList.remove("open");
        return;
    }

    try {
        const data = await api(`/autocomplete?text=${encodeURIComponent(text)}`);
        const items = [
            ...data.terms.map(t => ({ label: t.text, tag: "term" })),
            ...data.categories.map(c => ({ label: c.title, tag: "category" })),
            ...data.businesses.slice(0, 4).map(b => ({ label: b.name, tag: "business" })),
        ];
        if (items.length === 0) {
            acDropdown.classList.remove("open");
            return;
        }
        acDropdown.innerHTML = items.map(i =>
            `<li data-value="${escapeHtml(i.label)}">
                <span>${escapeHtml(i.label)}</span>
                <span class="ac-tag">${i.tag}</span>
            </li>`
        ).join("");
        acDropdown.classList.add("open");
    } catch (err) {
        // Silent fail — autocomplete shouldn't break the UI
    }
}, 200);

acInput.addEventListener("input", runAutocomplete);
acInput.addEventListener("focus", runAutocomplete);
acInput.addEventListener("blur",  () => setTimeout(() => acDropdown.classList.remove("open"), 150));

acDropdown.addEventListener("click", (e) => {
    const li = e.target.closest("li");
    if (!li) return;
    acInput.value = li.dataset.value;
    acDropdown.classList.remove("open");
    runSearch();
});

// =================================================================
// 2. COMPARE
// =================================================================

async function runCompare() {
    const id1 = $("#compare-id1").value.trim();
    const id2 = $("#compare-id2").value.trim();
    const out = $("#compare-results");

    if (!id1 || !id2) {
        toast("Both IDs are required", "error");
        return;
    }

    out.innerHTML = `<div class="loading-skeleton" style="height:240px"></div>`;
    out.classList.add("visible");

    try {
        const data = await api(`/compare?id1=${encodeURIComponent(id1)}&id2=${encodeURIComponent(id2)}`);
        const c = data.comparison;
        const r1 = c.restaurant_1, r2 = c.restaurant_2;
        const maxScore = Math.max(r1.popularity_score, r2.popularity_score) || 1;

        out.innerHTML = `
        <div class="compare-pair">
            ${renderCompareCard(r1, c.winner.id === r1.id, maxScore)}
            ${renderCompareCard(r2, c.winner.id === r2.id, maxScore)}
        </div>
        <div class="verdict">
            <div class="formula">popularity = rating × review_count</div>
            <div class="text">${escapeHtml(c.verdict)}</div>
        </div>`;
    } catch (err) {
        out.innerHTML = `<div class="empty-state"><p>${escapeHtml(err.message)}</p></div>`;
    }
}

function renderCompareCard(biz, isWinner, maxScore) {
    const fillPct = (biz.popularity_score / maxScore) * 100;
    return `
    <div class="compare-card ${isWinner ? "winner" : ""}">
        <h3>${escapeHtml(biz.name)}</h3>
        <p style="color:var(--text-mute); font-size:13px; margin-bottom:18px;">
            ${escapeHtml((biz.categories || []).join(" · ") || "—")}
        </p>
        <div class="compare-stat">
            <span class="label">Rating</span>
            <span class="value rating">${biz.rating}</span>
        </div>
        <div class="compare-stat">
            <span class="label">Reviews</span>
            <span class="value">${biz.review_count.toLocaleString()}</span>
        </div>
        <div class="compare-stat">
            <span class="label">Price</span>
            <span class="value">${escapeHtml(biz.price)}</span>
        </div>
        <div class="compare-stat">
            <span class="label">Currently</span>
            <span class="value">
                ${biz.is_currently_open
                    ? '<span class="open-tag">Open</span>'
                    : '<span class="open-tag closed-tag">Closed</span>'}
            </span>
        </div>
        <div class="compare-stat">
            <span class="label">Popularity score</span>
            <span class="value" style="color:var(--accent)">${biz.popularity_score.toLocaleString()}</span>
        </div>
        <div class="heuristic-bar">
            <div class="fill" style="width:${fillPct}%"></div>
        </div>
    </div>`;
}

$("#compare-btn").addEventListener("click", runCompare);

// =================================================================
// 3. LOCATOR
// =================================================================

async function runLocator(lat = 40.6943, lng = -73.9868, label = "NYU Tandon") {
    const radius = $("#locator-radius").value;
    const grid = $("#locator-grid");

    $("#locator-coords").textContent = `${lat.toFixed(4)}, ${lng.toFixed(4)} · ${label}`;
    grid.innerHTML = `
        <div class="loading-skeleton"></div>
        <div class="loading-skeleton"></div>
        <div class="loading-skeleton"></div>`;

    try {
        const data = await api(`/locator?lat=${lat}&lng=${lng}&radius=${radius}&limit=12`);
        const places = data.nearby_restaurants || [];
        if (places.length === 0) {
            grid.innerHTML = `<div class="empty-state"><p>No restaurants found in this radius.</p></div>`;
            return;
        }
        grid.innerHTML = places.map(p => renderCard(p)).join("");
    } catch (err) {
        grid.innerHTML = `<div class="empty-state"><p>${escapeHtml(err.message)}</p></div>`;
    }
}

$("#locator-btn").addEventListener("click", () => runLocator());
$("#locator-geo-btn").addEventListener("click", () => {
    if (!navigator.geolocation) {
        toast("Geolocation not supported in this browser", "error");
        return;
    }
    toast("Getting your location…");
    navigator.geolocation.getCurrentPosition(
        (pos) => runLocator(pos.coords.latitude, pos.coords.longitude, "Your location"),
        (err) => toast("Location denied — using NYU Tandon", "error"),
    );
});

attachCardListeners($("#locator-grid"));

// =================================================================
// 4. WISHLIST
// =================================================================

async function loadWishlist() {
    const grid = $("#wishlist-grid");
    grid.innerHTML = `<div class="loading-skeleton"></div>`;

    try {
        const data = await api(`/wishlist?user_id=${DEMO_USER_ID}`);
        const items = data.wishlist || [];

        // Update the in-memory set + counter
        wishlistSet = new Set(items.map(i => i.yelp_id));
        $("#wishlist-count").textContent = items.length;

        if (items.length === 0) {
            grid.innerHTML = `<div class="empty-state">
                <p>Your wishlist is empty.</p>
                <p style="margin-top:8px; font-size:13px;">
                    Tap <strong>☆ Save</strong> on any restaurant card to add it here.
                </p>
            </div>`;
            return;
        }

        // For each wishlist item, render a card based on the cached data we have
        grid.innerHTML = items.map(i => renderCard({
            id: i.yelp_id,
            name: i.name || i.yelp_id,
            categories: i.cuisine_type ? i.cuisine_type.split(",").map(s => s.trim()).filter(Boolean) : [],
            price: i.price_range || "N/A",
            address: ["Saved on " + new Date(i.date_added).toLocaleDateString()],
            image_url: "",
        }, { removable: true })).join("");
    } catch (err) {
        grid.innerHTML = `<div class="empty-state"><p>${escapeHtml(err.message)}</p></div>`;
    }
}

async function addToWishlist(yelp_id) {
    try {
        await api("/wishlist", {
            method: "POST",
            body: JSON.stringify({ user_id: DEMO_USER_ID, yelp_id }),
        });
        wishlistSet.add(yelp_id);
        $("#wishlist-count").textContent = wishlistSet.size;
        toast("Added to wishlist", "success");
    } catch (err) { toast(err.message, "error"); }
}

async function removeFromWishlist(yelp_id) {
    try {
        await api(`/wishlist?user_id=${DEMO_USER_ID}&yelp_id=${encodeURIComponent(yelp_id)}`, {
            method: "DELETE",
        });
        wishlistSet.delete(yelp_id);
        $("#wishlist-count").textContent = wishlistSet.size;
        toast("Removed from wishlist", "success");
    } catch (err) { toast(err.message, "error"); }
}

attachCardListeners($("#wishlist-grid"));

// =================================================================
// 5. NOTIFICATIONS
// =================================================================

async function loadNotifications() {
    const list = $("#notif-list");
    list.innerHTML = `<li class="loading-skeleton" style="height:80px"></li>`;

    try {
        const data = await api(`/notifications?user_id=${DEMO_USER_ID}`);
        const notifs = data.notifications || [];

        // Update the alert badge
        const badge = $("#notif-count");
        badge.textContent = data.unread_count;
        badge.dataset.hasUnread = data.unread_count > 0 ? "true" : "false";

        if (notifs.length === 0) {
            list.innerHTML = `<li class="empty-state"><p>No alerts yet — check back later.</p></li>`;
            return;
        }

        list.innerHTML = notifs.map(n => `
            <li class="notif-item ${n.is_read ? "" : "unread"}">
                <span class="dot-marker"></span>
                <div>
                    <div class="notif-title">${escapeHtml(n.event_title || "DineWise alert")}</div>
                    <div class="notif-message">${escapeHtml(n.message)}</div>
                    <div class="notif-meta">
                        ${n.event_description ? escapeHtml(n.event_description) + " · " : ""}
                        ${new Date(n.timestamp).toLocaleString()}
                    </div>
                </div>
                ${n.is_read ? "" : `<button class="notif-action" data-id="${n.notif_id}">Mark read</button>`}
            </li>
        `).join("");
    } catch (err) {
        list.innerHTML = `<li class="empty-state"><p>${escapeHtml(err.message)}</p></li>`;
    }
}

$("#notif-list").addEventListener("click", async (e) => {
    const btn = e.target.closest(".notif-action");
    if (!btn) return;
    try {
        await api(`/notifications/${btn.dataset.id}/read`, { method: "POST" });
        loadNotifications();
    } catch (err) { toast(err.message, "error"); }
});

$("#mark-all-read").addEventListener("click", async () => {
    try {
        await api(`/notifications/read-all`, {
            method: "POST",
            body: JSON.stringify({ user_id: DEMO_USER_ID }),
        });
        loadNotifications();
        toast("All caught up", "success");
    } catch (err) { toast(err.message, "error"); }
});

// =================================================================
// 6. DETAIL MODAL (business details + reviews)
// =================================================================

async function openDetailModal(id) {
    const modal = $("#modal");
    const body = $("#modal-body");

    body.innerHTML = `<div class="loading-skeleton" style="height:300px"></div>`;
    modal.classList.remove("hidden");

    try {
        // Two parallel calls: details + reviews
        const [detailData, reviewData] = await Promise.all([
            api(`/business/${encodeURIComponent(id)}`),
            api(`/reviews?id=${encodeURIComponent(id)}`).catch(err => ({ reviews: [], _error: err.message })),
        ]);

        const b = detailData.business;
        const reviews = reviewData.reviews || [];

        const photoUrl = b.image_url || (b.photos && b.photos[0]) || "";
        const address = (b.address || []).join(", ");
        const cats = (b.categories || []).join(" · ");

        body.innerHTML = `
        <div class="modal-hero" style="background-image:url('${escapeHtml(photoUrl)}')"></div>
        <div class="modal-body-inner">
            <h2>${escapeHtml(b.name)}</h2>
            <div class="card-meta" style="margin-bottom:14px">
                ${b.rating ? `<span class="rating">${b.rating}</span>` : ""}
                ${b.review_count ? `<span>${b.review_count.toLocaleString()} reviews</span>` : ""}
                <span class="dot">·</span>
                <span class="price">${escapeHtml(b.price || "—")}</span>
                ${b.is_closed
                    ? '<span class="open-tag closed-tag">Closed</span>'
                    : '<span class="open-tag">Open now</span>'}
            </div>
            <div class="card-categories" style="margin-bottom:8px">${escapeHtml(cats)}</div>
            <div style="color:var(--text-soft); font-size:14px; margin-bottom:6px">${escapeHtml(address)}</div>
            ${b.phone ? `<div style="color:var(--text-soft); font-size:14px">${escapeHtml(b.phone)}</div>` : ""}

            <div class="modal-reviews">
                <h3>What people are saying</h3>
                ${reviews.length === 0
                    ? `<p style="color:var(--text-mute)">${reviewData._error || "No review excerpts available."}</p>`
                    : reviews.map(r => `
                        <div class="review-item">
                            <div class="review-head">
                                <div class="review-avatar" style="background-image:url('${escapeHtml(r.user_image)}')"></div>
                                <div>
                                    <div class="review-name">${escapeHtml(r.user_name)}</div>
                                    <div class="review-rating">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</div>
                                </div>
                            </div>
                            <div class="review-text">${escapeHtml(r.text)}</div>
                        </div>
                    `).join("")
                }
            </div>

            <div style="margin-top:24px; display:flex; gap:10px;">
                <a class="ghost-btn" href="${escapeHtml(b.url)}" target="_blank" rel="noopener">View on Yelp ↗</a>
                <button class="ghost-btn" id="modal-save-btn">
                    ${wishlistSet.has(b.id) ? "★ Saved to wishlist" : "☆ Save to wishlist"}
                </button>
            </div>
        </div>`;

        $("#modal-save-btn").addEventListener("click", async () => {
            if (wishlistSet.has(b.id)) {
                await removeFromWishlist(b.id);
            } else {
                await addToWishlist(b.id);
            }
            $("#modal-save-btn").textContent =
                wishlistSet.has(b.id) ? "★ Saved to wishlist" : "☆ Save to wishlist";
        });

    } catch (err) {
        body.innerHTML = `<div class="modal-body-inner">
            <h2>Couldn't load details</h2>
            <p style="color:var(--text-soft); margin-top:8px">${escapeHtml(err.message)}</p>
        </div>`;
    }
}

$("#modal-close").addEventListener("click", () => $("#modal").classList.add("hidden"));
$(".modal-backdrop").addEventListener("click", () => $("#modal").classList.add("hidden"));
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") $("#modal").classList.add("hidden");
});

// =================================================================
// INIT
// =================================================================

(async function init() {
    // Pre-load the wishlist so card "save" states are accurate immediately
    try {
        const data = await api(`/wishlist?user_id=${DEMO_USER_ID}`);
        wishlistSet = new Set((data.wishlist || []).map(i => i.yelp_id));
        $("#wishlist-count").textContent = data.wishlist.length;
    } catch (err) {
        console.warn("Could not load wishlist on init:", err);
    }

    // Pre-load notification count for the badge
    try {
        const data = await api(`/notifications?user_id=${DEMO_USER_ID}`);
        const badge = $("#notif-count");
        badge.textContent = data.unread_count;
        badge.dataset.hasUnread = data.unread_count > 0 ? "true" : "false";
    } catch (err) {
        console.warn("Could not load notifications on init:", err);
    }

    // Trigger one default search so the page isn't empty on load —
    // gives a great first impression for the demo
    runSearch();
})();
