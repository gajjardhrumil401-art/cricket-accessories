// Main JavaScript file for PitchCraft Cricket Store

document.addEventListener('DOMContentLoaded', function () {
    const csrfToken = document.body.dataset.csrfToken || getCookie('csrftoken') || '';

    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-hide Django flash alerts after 5 seconds
    setTimeout(function () {
        document.querySelectorAll('.main-content .alert').forEach(function (alert) {
            bootstrap.Alert.getOrCreateInstance(alert).close();
        });
    }, 5000);

    // Dark / Light Mode Toggle
    const themeToggleBtn = document.getElementById('themeToggle');
    const themeToggleIcon = document.getElementById('themeToggleIcon');

    function syncThemeIcon(theme) {
        if (!themeToggleIcon) return;
        themeToggleIcon.className = theme === 'dark' ? 'fas fa-sun text-warning' : 'fas fa-moon';
    }

    syncThemeIcon(document.documentElement.getAttribute('data-theme') || 'light');

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', function () {
            const active = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
            const next = active === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', next);
            try { localStorage.setItem('cricket_theme', next); } catch (e) {}
            syncThemeIcon(next);
        });
    }

    // Keyboard shortcut '/' to focus navbar search
    document.addEventListener('keydown', function (e) {
        if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey) {
            const tag = (document.activeElement?.tagName || '').toLowerCase();
            if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
            const searchBox = document.getElementById('liveSearchInput');
            if (searchBox) {
                e.preventDefault();
                searchBox.focus();
            }
        }
    });

    // Navbar scroll state & Back to Top button
    const navbar = document.querySelector('.navbar-smooth');
    const backToTopBtn = document.getElementById('backToTop');
    let scrollTicking = false;

    function updateScrollUI() {
        const y = window.scrollY || window.pageYOffset;
        if (navbar) navbar.classList.toggle('scrolled', y > 16);
        if (backToTopBtn) backToTopBtn.classList.toggle('visible', y > 300);
        scrollTicking = false;
    }

    window.addEventListener('scroll', function () {
        if (!scrollTicking) {
            window.requestAnimationFrame(updateScrollUI);
            scrollTicking = true;
        }
    }, { passive: true });
    updateScrollUI();

    if (backToTopBtn) {
        backToTopBtn.addEventListener('click', function () {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }

    // Smooth scroll-reveal via IntersectionObserver
    const revealEls = document.querySelectorAll('.reveal-on-scroll');
    if (revealEls.length > 0) {
        if ('IntersectionObserver' in window) {
            const revealObserver = new IntersectionObserver(function (entries, observer) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('is-visible');
                        observer.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.08, rootMargin: '0px 0px -24px 0px' });
            revealEls.forEach(function (el) { revealObserver.observe(el); });
        } else {
            revealEls.forEach(function (el) { el.classList.add('is-visible'); });
        }
    }

    // Smooth scroll for valid in-page anchor links
    document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');
            if (!href || href === '#' || this.hasAttribute('data-bs-toggle')) return;
            const target = document.querySelector(href);
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth' });
            }
        });
    });

    // Auto-submit sort select
    document.querySelectorAll('.js-auto-submit').forEach(function (selectEl) {
        selectEl.addEventListener('change', function () {
            if (this.form) this.form.submit();
        });
    });

    // Size chips on Product Detail
    const sizeChipsWrap = document.getElementById('sizeChipsWrap');
    const selectedSizeInput = document.getElementById('selectedSizeInput');
    if (sizeChipsWrap && selectedSizeInput) {
        sizeChipsWrap.addEventListener('click', function (e) {
            const btn = e.target.closest('.size-chip-btn');
            if (!btn) return;
            sizeChipsWrap.querySelectorAll('.size-chip-btn').forEach(function (b) { b.classList.remove('active'); });
            btn.classList.add('active');
            selectedSizeInput.value = btn.dataset.size || '';
        });
    }

    // Quantity stepper buttons on Product Detail
    document.querySelectorAll('.js-qty-step').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const input = document.getElementById('detailQtyInput');
            if (!input) return;
            const delta = parseInt(this.dataset.delta, 10) || 0;
            const min = parseInt(input.getAttribute('min'), 10) || 1;
            const max = parseInt(input.getAttribute('max'), 10) || 99;
            let val = (parseInt(input.value, 10) || 1) + delta;
            val = Math.max(min, Math.min(max, val));
            input.value = val;
        });
    });

    // Wishlist AJAX Toggle (delegated across Home, Products, Detail)
    document.addEventListener('click', function (e) {
        const btn = e.target.closest('.js-wishlist-btn');
        if (!btn) return;
        const url = btn.dataset.wishlistUrl;
        if (!url) return;

        const body = new URLSearchParams();
        body.append('csrfmiddlewaretoken', csrfToken);

        fetch(url, {
            method: 'POST',
            headers: { 'X-Requested-With': 'XMLHttpRequest' },
            body: body
        })
        .then(function (r) {
            if (!r.ok) throw new Error('Wishlist failed');
            return r.json();
        })
        .then(function (data) {
            if (!data.success) return;
            btn.classList.toggle('active', data.in_wishlist);
            const icon = btn.querySelector('i');
            if (icon) {
                icon.className = data.in_wishlist ? 'fas fa-heart' : 'far fa-heart';
            }
            const badge = document.getElementById('nav-wishlist-badge');
            if (badge) {
                badge.textContent = data.wishlist_count;
                badge.classList.toggle('d-none', data.wishlist_count <= 0);
            }
            showNotification(
                data.in_wishlist ? `${data.product_name} saved to wishlist` : `${data.product_name} removed from wishlist`,
                data.in_wishlist ? 'success' : 'info'
            );
        })
        .catch(function () {
            showNotification('Could not update wishlist.', 'warning');
        });
    });

    // Live Navbar Search Dropdown
    const searchInput = document.getElementById('liveSearchInput');
    const searchDropdown = document.getElementById('liveSearchDropdown');
    if (searchInput && searchDropdown) {
        const searchUrl = searchInput.dataset.searchUrl;
        let searchTimer = null;

        function closeSearchDropdown() {
            searchDropdown.classList.remove('open');
        }

        function renderSearchResults(results, query) {
            searchDropdown.innerHTML = '';
            if (!results || results.length === 0) {
                const empty = document.createElement('div');
                empty.className = 'p-3 text-center text-muted small';
                empty.textContent = `No products matching "${query}"`;
                searchDropdown.appendChild(empty);
                searchDropdown.classList.add('open');
                return;
            }

            results.forEach(function (item) {
                const link = document.createElement('a');
                link.href = item.url;
                link.className = 'search-result-item';

                if (item.image_url) {
                    const img = document.createElement('img');
                    img.src = item.image_url;
                    img.alt = item.name;
                    img.className = 'search-result-thumb';
                    link.appendChild(img);
                } else {
                    const thumb = document.createElement('div');
                    thumb.className = 'search-result-thumb d-flex align-items-center justify-content-center';
                    thumb.innerHTML = '<i class="fas fa-baseball-bat-ball text-muted"></i>';
                    link.appendChild(thumb);
                }

                const info = document.createElement('div');
                info.className = 'flex-grow-1 min-w-0';
                const title = document.createElement('div');
                title.className = 'fw-semibold small text-truncate';
                title.textContent = item.name;
                const cat = document.createElement('div');
                cat.className = 'text-muted';
                cat.style.fontSize = '0.75rem';
                cat.textContent = item.category;
                info.appendChild(title);
                info.appendChild(cat);

                const price = document.createElement('span');
                price.className = 'fw-bold text-primary small text-nowrap';
                price.textContent = '₹' + item.price;

                link.appendChild(info);
                link.appendChild(price);
                searchDropdown.appendChild(link);
            });

            searchDropdown.classList.add('open');
        }

        searchInput.addEventListener('input', function () {
            clearTimeout(searchTimer);
            const q = this.value.trim();
            if (q.length < 2) {
                closeSearchDropdown();
                return;
            }
            searchTimer = setTimeout(function () {
                fetch(`${searchUrl}?q=${encodeURIComponent(q)}`, {
                    headers: { 'X-Requested-With': 'XMLHttpRequest' }
                })
                .then(function (res) { return res.json(); })
                .then(function (data) { renderSearchResults(data.results, q); })
                .catch(function () { closeSearchDropdown(); });
            }, 220);
        });

        searchInput.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') closeSearchDropdown();
        });

        document.addEventListener('click', function (e) {
            if (!searchInput.contains(e.target) && !searchDropdown.contains(e.target)) {
                closeSearchDropdown();
            }
        });
    }

    // Quantity input validation
    document.querySelectorAll('input[name="quantity"]').forEach(function (input) {
        input.addEventListener('change', function () {
            const max = parseInt(input.getAttribute('max'), 10);
            const value = parseInt(input.value, 10);
            if (!isNaN(max) && value > max) {
                input.value = max;
                showNotification('Maximum quantity available: ' + max, 'warning');
            }
            if (isNaN(value) || value < 1) input.value = 1;
        });
    });

    // Price range validation
    const minPriceInput = document.querySelector('input[name="min_price"]');
    const maxPriceInput = document.querySelector('input[name="max_price"]');
    if (minPriceInput && maxPriceInput) {
        minPriceInput.addEventListener('input', function () {
            if (maxPriceInput.value && parseFloat(this.value) > parseFloat(maxPriceInput.value)) {
                this.value = maxPriceInput.value;
            }
        });
        maxPriceInput.addEventListener('input', function () {
            if (minPriceInput.value && parseFloat(this.value) < parseFloat(minPriceInput.value)) {
                this.value = minPriceInput.value;
            }
        });
    }

    // Cart badge & summary sync helpers
    function updateCartBadge(count) {
        const badge = document.getElementById('nav-cart-badge');
        const miniBadge = document.getElementById('miniCartBadgeCount');
        if (miniBadge) miniBadge.textContent = count;
        if (!badge) return;
        badge.textContent = count;
        if (count > 0) {
            badge.classList.remove('d-none');
            badge.classList.remove('cart-badge-pop');
            void badge.offsetWidth;
            badge.classList.add('cart-badge-pop');
        } else {
            badge.classList.add('d-none');
        }
    }

    function syncPromoProgress(progress) {
        if (!progress) return;
        const pageBar = document.getElementById('cartPromoProgressBar');
        const pageText = document.getElementById('cartPromoProgressText');
        if (pageBar) pageBar.style.width = progress.percent + '%';
        if (pageText) pageText.innerHTML = `<i class="fas fa-gift text-primary me-1"></i>`;
        if (pageText) pageText.appendChild(document.createTextNode(progress.message));

        const miniBar = document.getElementById('miniCartPromoBar');
        const miniText = document.getElementById('miniCartPromoText');
        if (miniBar) miniBar.style.width = progress.percent + '%';
        if (miniText) miniText.textContent = progress.message;
    }

    function syncCartSummary(data) {
        updateCartBadge(data.cart_count);
        syncPromoProgress(data.promo_progress);

        const countEl = document.getElementById('cart-items-count');
        const subtotalEl = document.getElementById('cart-subtotal');
        const discountRow = document.getElementById('cart-discount-row');
        const discountEl = document.getElementById('cart-discount');
        const promoBadge = document.getElementById('cart-promo-badge');
        const shippingEl = document.getElementById('cart-shipping');
        const taxEl = document.getElementById('cart-tax');
        const totalEl = document.getElementById('cart-total');

        if (countEl) countEl.textContent = data.cart_count;
        if (subtotalEl && data.subtotal !== undefined) subtotalEl.textContent = '₹' + data.subtotal;
        if (shippingEl && data.shipping !== undefined) {
            const isFree = parseFloat(data.shipping) === 0;
            shippingEl.textContent = isFree ? 'Free' : '₹' + data.shipping;
            shippingEl.className = isFree ? 'text-success fw-medium' : '';
        }
        if (taxEl && data.tax !== undefined) taxEl.textContent = '₹' + data.tax;
        if (totalEl && data.cart_total !== undefined) totalEl.textContent = '₹' + data.cart_total;

        if (discountRow && discountEl) {
            const hasDiscount = data.discount && parseFloat(data.discount) > 0;
            discountRow.classList.toggle('d-none', !hasDiscount);
            discountEl.textContent = '-₹' + (data.discount || '0.00');
            if (promoBadge) promoBadge.textContent = data.promo_code || '';
        }
    }

    // Delegated AJAX Add-to-Cart
    document.addEventListener('submit', function (e) {
        const form = e.target;
        if (!form.classList || !form.classList.contains('js-ajax-cart-form')) return;
        e.preventDefault();

        const submitBtn = form.querySelector('button[type="submit"]');
        const originalHtml = submitBtn ? submitBtn.innerHTML : '';

        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        }

        fetch(form.action, {
            method: 'POST',
            headers: { 'X-Requested-With': 'XMLHttpRequest' },
            body: new FormData(form)
        })
        .then(function (response) {
            return response.json().then(function (data) {
                return { ok: response.ok, data: data };
            });
        })
        .then(function (res) {
            if (!res.ok || !res.data.success) {
                showNotification(res.data.error || 'Could not add item to cart', 'warning');
                if (submitBtn) {
                    submitBtn.innerHTML = originalHtml;
                    submitBtn.disabled = false;
                }
                return;
            }

            updateCartBadge(res.data.cart_count);
            const cartLink = document.getElementById('navCartLink');
            const cartUrl = cartLink ? cartLink.getAttribute('href') : '/cart/';
            const name = res.data.product_name || form.dataset.productName || 'Item';
            const sizeText = res.data.size ? ` (${res.data.size})` : '';
            showNotification(`${name}${sizeText} added to cart`, 'success', {
                label: 'Open Cart',
                onClick: function () { openMiniCartDrawer(); },
                url: cartUrl
            });

            if (submitBtn) {
                submitBtn.innerHTML = '<i class="fas fa-check"></i>';
                setTimeout(function () {
                    submitBtn.innerHTML = originalHtml;
                    submitBtn.disabled = false;
                }, 1000);
            }
        })
        .catch(function () {
            if (submitBtn) {
                submitBtn.innerHTML = originalHtml;
                submitBtn.disabled = false;
            }
            form.submit();
        });
    });

    // Slide-Over Mini Cart Drawer
    const navCartLink = document.getElementById('navCartLink');
    const miniCartEl = document.getElementById('miniCartOffcanvas');
    const miniCartBody = document.getElementById('miniCartBody');
    const miniCartFooter = document.getElementById('miniCartFooter');

    function renderMiniCart(data) {
        if (!miniCartBody || !miniCartFooter) return;
        updateCartBadge(data.cart_count);
        syncPromoProgress(data.promo_progress);

        if (!data.items || data.items.length === 0) {
            miniCartFooter.classList.add('d-none');
            const productsLink = document.querySelector('a[href*="/products/"]')?.getAttribute('href') || '/products/';
            miniCartBody.innerHTML = `
                <div class="text-center py-5">
                    <i class="fas fa-shopping-cart fa-3x text-muted mb-3"></i>
                    <h6>Your cart is empty</h6>
                    <p class="text-muted small mb-3">Add cricket gear to see it here.</p>
                    <a href="${productsLink}" class="btn btn-primary btn-sm">Browse Products</a>
                </div>
            `;
            return;
        }

        miniCartBody.innerHTML = '';
        data.items.forEach(function (item) {
            const row = document.createElement('div');
            row.className = 'mini-cart-item';

            if (item.image_url) {
                const img = document.createElement('img');
                img.src = item.image_url;
                img.alt = item.name;
                img.className = 'mini-cart-thumb';
                row.appendChild(img);
            } else {
                const placeholder = document.createElement('div');
                placeholder.className = 'mini-cart-thumb d-flex align-items-center justify-content-center';
                placeholder.innerHTML = '<i class="fas fa-baseball-bat-ball text-muted"></i>';
                row.appendChild(placeholder);
            }

            const details = document.createElement('div');
            details.className = 'flex-grow-1 min-w-0';

            const nameLink = document.createElement('a');
            nameLink.href = item.url;
            nameLink.className = 'fw-semibold small text-decoration-none d-block text-truncate';
            nameLink.style.color = 'var(--text-main)';
            nameLink.textContent = item.size ? `${item.name} (${item.size})` : item.name;

            const priceMeta = document.createElement('div');
            priceMeta.className = 'text-muted small mb-2';
            priceMeta.textContent = `₹${item.price} × ${item.quantity} = ₹${item.total_price}`;

            const controls = document.createElement('div');
            controls.className = 'd-flex align-items-center justify-content-between';

            const stepper = document.createElement('div');
            stepper.className = 'btn-group btn-group-sm';

            const decBtn = document.createElement('button');
            decBtn.type = 'button';
            decBtn.className = 'btn btn-outline-secondary';
            decBtn.textContent = '−';
            decBtn.addEventListener('click', function () {
                if (item.quantity <= 1) {
                    mutateMiniCart(item.remove_url, { size: item.size || '' });
                } else {
                    mutateMiniCart(item.update_url, { quantity: item.quantity - 1, override: 'True', size: item.size || '' });
                }
            });

            const qtyLabel = document.createElement('span');
            qtyLabel.className = 'btn btn-outline-secondary disabled px-2';
            qtyLabel.textContent = item.quantity;

            const incBtn = document.createElement('button');
            incBtn.type = 'button';
            incBtn.className = 'btn btn-outline-secondary';
            incBtn.textContent = '+';
            incBtn.disabled = item.quantity >= item.max_stock;
            incBtn.addEventListener('click', function () {
                mutateMiniCart(item.update_url, { quantity: item.quantity + 1, override: 'True', size: item.size || '' });
            });

            stepper.appendChild(decBtn);
            stepper.appendChild(qtyLabel);
            stepper.appendChild(incBtn);

            const remBtn = document.createElement('button');
            remBtn.type = 'button';
            remBtn.className = 'btn btn-link btn-sm text-danger p-0 text-decoration-none';
            remBtn.innerHTML = '<i class="fas fa-trash"></i>';
            remBtn.setAttribute('aria-label', 'Remove item');
            remBtn.addEventListener('click', function () {
                mutateMiniCart(item.remove_url, { size: item.size || '' });
            });

            controls.appendChild(stepper);
            controls.appendChild(remBtn);

            details.appendChild(nameLink);
            details.appendChild(priceMeta);
            details.appendChild(controls);
            row.appendChild(details);
            miniCartBody.appendChild(row);
        });

        document.getElementById('miniCartSubtotal').textContent = '₹' + data.subtotal;
        document.getElementById('miniCartTotal').textContent = '₹' + data.cart_total;
        const miniShip = document.getElementById('miniCartShipping');
        const miniTax = document.getElementById('miniCartTax');
        if (miniShip && data.shipping !== undefined) {
            miniShip.textContent = parseFloat(data.shipping) === 0 ? 'Free' : '₹' + data.shipping;
        }
        if (miniTax && data.tax !== undefined) {
            miniTax.textContent = '₹' + data.tax;
        }

        const discountRow = document.getElementById('miniCartDiscountRow');
        const hasDiscount = data.discount && parseFloat(data.discount) > 0;
        discountRow.classList.toggle('d-none', !hasDiscount);
        if (hasDiscount) {
            document.getElementById('miniCartPromoCode').textContent = data.promo_code || '';
            document.getElementById('miniCartDiscount').textContent = '-₹' + data.discount;
        }

        miniCartFooter.classList.remove('d-none');
    }

    function fetchMiniCart() {
        if (!navCartLink || !miniCartBody) return;
        const url = navCartLink.dataset.miniCartUrl;
        if (!url) return;
        fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then(function (r) { return r.json(); })
            .then(renderMiniCart)
            .catch(function () {
                miniCartBody.innerHTML = '<div class="text-center py-4 text-muted">Unable to load cart.</div>';
            });
    }

    function mutateMiniCart(url, params) {
        const body = new URLSearchParams();
        body.append('csrfmiddlewaretoken', csrfToken);
        if (params) {
            Object.keys(params).forEach(function (k) { body.append(k, params[k]); });
        }
        fetch(url, {
            method: 'POST',
            headers: { 'X-Requested-With': 'XMLHttpRequest' },
            body: body
        })
        .then(function (r) { return r.json(); })
        .then(function () {
            fetchMiniCart();
            if (document.getElementById('cart-page-root')) {
                window.location.reload();
            }
        });
    }

    function openMiniCartDrawer() {
        if (!miniCartEl) return;
        bootstrap.Offcanvas.getOrCreateInstance(miniCartEl).show();
        fetchMiniCart();
    }

    if (navCartLink && miniCartEl) {
        navCartLink.addEventListener('click', function (e) {
            if (e.ctrlKey || e.metaKey || e.shiftKey) return;
            e.preventDefault();
            openMiniCartDrawer();
        });
    }

    // Product Quick View Modal
    const quickViewModalEl = document.getElementById('quickViewModal');
    const quickViewTitle = document.getElementById('quickViewTitle');
    const quickViewBody = document.getElementById('quickViewBody');

    document.addEventListener('click', function (e) {
        const btn = e.target.closest('.js-quick-view-btn');
        if (!btn || !quickViewModalEl || !quickViewBody) return;

        const url = btn.dataset.quickViewUrl;
        if (!url) return;

        quickViewTitle.textContent = 'Product Preview';
        quickViewBody.innerHTML = '<div class="text-center py-5"><div class="spinner-border text-success" role="status"></div></div>';
        bootstrap.Modal.getOrCreateInstance(quickViewModalEl).show();

        fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
            .then(function (r) {
                if (!r.ok) throw new Error('Failed');
                return r.json();
            })
            .then(function (p) {
                quickViewTitle.textContent = p.name;
                quickViewBody.innerHTML = '';

                const row = document.createElement('div');
                row.className = 'row g-4 align-items-center';

                const imgCol = document.createElement('div');
                imgCol.className = 'col-md-5';
                if (p.image_url) {
                    const img = document.createElement('img');
                    img.src = p.image_url;
                    img.alt = p.name;
                    img.className = 'img-fluid studio-thumb w-100';
                    img.style.maxHeight = '280px';
                    imgCol.appendChild(img);
                } else {
                    const box = document.createElement('div');
                    box.className = 'bg-light rounded d-flex align-items-center justify-content-center';
                    box.style.height = '240px';
                    box.innerHTML = '<i class="fas fa-baseball-bat-ball fa-4x text-muted"></i>';
                    imgCol.appendChild(box);
                }

                const infoCol = document.createElement('div');
                infoCol.className = 'col-md-7';

                const badge = document.createElement('span');
                badge.className = 'badge bg-success bg-opacity-10 text-success mb-2';
                badge.textContent = p.category;

                const heading = document.createElement('h4');
                heading.className = 'fw-bold mb-1';
                heading.textContent = p.name;

                const ratingDiv = document.createElement('div');
                ratingDiv.className = 'rating small mb-2';
                const fullStars = Math.round(p.avg_rating || 0);
                for (let i = 1; i <= 5; i++) {
                    const star = document.createElement('i');
                    star.className = i <= fullStars ? 'fas fa-star' : 'far fa-star';
                    ratingDiv.appendChild(star);
                }
                const revCount = document.createElement('span');
                revCount.className = 'text-muted ms-1';
                revCount.textContent = `(${p.review_count} reviews)`;
                ratingDiv.appendChild(revCount);

                const priceEl = document.createElement('h3');
                priceEl.className = 'text-primary fw-bold mb-2';
                priceEl.textContent = '₹' + p.price;

                const desc = document.createElement('p');
                desc.className = 'text-muted small mb-3';
                desc.textContent = p.description || 'Quality cricket equipment built for performance.';

                infoCol.appendChild(badge);
                infoCol.appendChild(heading);
                infoCol.appendChild(ratingDiv);
                infoCol.appendChild(priceEl);
                infoCol.appendChild(desc);

                const actionsWrap = document.createElement('div');
                actionsWrap.className = 'd-flex flex-wrap gap-2 align-items-center';

                if (p.stock > 0) {
                    const form = document.createElement('form');
                    form.action = p.add_to_cart_url;
                    form.method = 'post';
                    form.className = 'd-flex flex-wrap gap-2 align-items-center js-ajax-cart-form';
                    form.dataset.productName = p.name;

                    const csrfInput = document.createElement('input');
                    csrfInput.type = 'hidden';
                    csrfInput.name = 'csrfmiddlewaretoken';
                    csrfInput.value = csrfToken;

                    const overrideInput = document.createElement('input');
                    overrideInput.type = 'hidden';
                    overrideInput.name = 'override';
                    overrideInput.value = 'False';

                    form.appendChild(csrfInput);
                    form.appendChild(overrideInput);

                    if (p.sizes && p.sizes.length > 0) {
                        const sizeSelect = document.createElement('select');
                        sizeSelect.name = 'size';
                        sizeSelect.className = 'form-select form-select-sm';
                        sizeSelect.style.width = 'auto';
                        p.sizes.forEach(function (sz) {
                            const opt = document.createElement('option');
                            opt.value = sz;
                            opt.textContent = sz;
                            sizeSelect.appendChild(opt);
                        });
                        form.appendChild(sizeSelect);
                    }

                    const qtyInput = document.createElement('input');
                    qtyInput.type = 'number';
                    qtyInput.name = 'quantity';
                    qtyInput.value = '1';
                    qtyInput.min = '1';
                    qtyInput.max = String(Math.min(p.stock, 20));
                    qtyInput.className = 'form-control form-control-sm';
                    qtyInput.style.width = '68px';

                    const addBtn = document.createElement('button');
                    addBtn.type = 'submit';
                    addBtn.className = 'btn btn-primary btn-sm';
                    addBtn.innerHTML = '<i class="fas fa-cart-plus me-1"></i> Add to Cart';

                    form.appendChild(qtyInput);
                    form.appendChild(addBtn);
                    actionsWrap.appendChild(form);
                } else {
                    const oos = document.createElement('span');
                    oos.className = 'badge bg-danger';
                    oos.textContent = 'Out of Stock';
                    actionsWrap.appendChild(oos);
                }

                const detailLink = document.createElement('a');
                detailLink.href = p.url;
                detailLink.className = 'btn btn-outline-primary btn-sm';
                detailLink.textContent = 'Full Details';
                actionsWrap.appendChild(detailLink);

                infoCol.appendChild(actionsWrap);
                row.appendChild(imgCol);
                row.appendChild(infoCol);
                quickViewBody.appendChild(row);
            })
            .catch(function () {
                quickViewBody.innerHTML = '<div class="text-center py-4 text-muted">Could not load product preview.</div>';
            });
    });

    // Interactive 5-Star Rating Picker
    const starPicker = document.getElementById('reviewStarPicker');
    const ratingSelect = document.getElementById('id_rating');
    if (starPicker && ratingSelect) {
        const starBtns = Array.from(starPicker.querySelectorAll('.star-picker-btn'));
        let selectedVal = parseInt(ratingSelect.value, 10) || 5;
        ratingSelect.value = String(selectedVal);

        function paintStars(value, hoverVal) {
            starBtns.forEach(function (btn) {
                const v = parseInt(btn.dataset.value, 10);
                btn.classList.toggle('active', v <= value);
                btn.classList.toggle('hovered', hoverVal > 0 && v <= hoverVal);
            });
        }

        paintStars(selectedVal, 0);

        starBtns.forEach(function (btn) {
            const val = parseInt(btn.dataset.value, 10);
            btn.addEventListener('mouseenter', function () { paintStars(selectedVal, val); });
            btn.addEventListener('click', function () {
                selectedVal = val;
                ratingSelect.value = String(val);
                paintStars(selectedVal, 0);
            });
        });

        starPicker.addEventListener('mouseleave', function () {
            paintStars(selectedVal, 0);
        });
    }

    // Cart page: AJAX quantity update, removal, promo form & 1-click coupon chips
    document.querySelectorAll('.js-cart-update-form').forEach(function (form) {
        const qtySelect = form.querySelector('select[name="quantity"], input[name="quantity"]');
        if (qtySelect) {
            qtySelect.classList.add('form-select', 'form-select-sm');
            qtySelect.addEventListener('change', function () {
                form.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
            });
        }

        form.addEventListener('submit', function (e) {
            e.preventDefault();
            const submitBtn = form.querySelector('button[type="submit"]');
            const icon = submitBtn ? submitBtn.querySelector('i') : null;
            if (icon) icon.classList.add('fa-spin');
            if (submitBtn) submitBtn.disabled = true;

            fetch(form.action, {
                method: 'POST',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                body: new FormData(form)
            })
            .then(function (response) {
                if (!response.ok) throw new Error('Update failed');
                return response.json();
            })
            .then(function (data) {
                if (!data.success) throw new Error('Update failed');
                const row = form.closest('.cart-item-row');
                const itemTotalEl = row ? row.querySelector('.js-item-total') : null;
                if (itemTotalEl && data.item_total !== undefined) {
                    itemTotalEl.textContent = '₹' + data.item_total;
                }
                syncCartSummary(data);
                showNotification('Cart updated', 'success');
            })
            .catch(function () { form.submit(); })
            .finally(function () {
                if (icon) icon.classList.remove('fa-spin');
                if (submitBtn) submitBtn.disabled = false;
            });
        });
    });

    document.querySelectorAll('.js-cart-remove-form').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            const row = form.closest('.cart-item-row');
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) submitBtn.disabled = true;

            fetch(form.action, {
                method: 'POST',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                body: new FormData(form)
            })
            .then(function (response) {
                if (!response.ok) throw new Error('Remove failed');
                return response.json();
            })
            .then(function (data) {
                if (!data.success) throw new Error('Remove failed');
                syncCartSummary(data);
                showNotification((data.product_name || 'Item') + ' removed from cart', 'info');

                if (row) {
                    row.classList.add('removing');
                    setTimeout(function () {
                        row.remove();
                        if (data.cart_count === 0) {
                            const contentRow = document.getElementById('cart-content-row');
                            if (contentRow) {
                                const productsUrl = document.querySelector('a[href*="/products/"]')?.getAttribute('href') || '/products/';
                                contentRow.outerHTML = `
                                    <div class="text-center py-5">
                                        <i class="fas fa-shopping-cart fa-4x text-muted mb-3"></i>
                                        <h3>Your cart is empty</h3>
                                        <p class="text-muted mb-4">Looks like you haven't added any products to your cart yet.</p>
                                        <a href="${productsUrl}" class="btn btn-primary">
                                            <i class="fas fa-shopping-bag"></i> Start Shopping
                                        </a>
                                    </div>
                                `;
                            }
                        }
                    }, 280);
                }
            })
            .catch(function () {
                if (submitBtn) submitBtn.disabled = false;
                form.submit();
            });
        });
    });

    const promoForm = document.querySelector('.js-promo-form');
    if (promoForm) {
        promoForm.addEventListener('submit', function (e) {
            e.preventDefault();
            fetch(promoForm.action, {
                method: 'POST',
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                body: new FormData(promoForm)
            })
            .then(function (r) {
                return r.json().then(function (d) { return { ok: r.ok, data: d }; });
            })
            .then(function (res) {
                if (res.ok && res.data.success) {
                    syncCartSummary(res.data);
                    showNotification(res.data.message || 'Promo applied!', 'success');
                    setTimeout(function () { window.location.reload(); }, 600);
                } else {
                    showNotification(res.data.message || 'Invalid promo code', 'warning');
                }
            })
            .catch(function () { promoForm.submit(); });
        });

        document.querySelectorAll('.js-coupon-chip').forEach(function (chip) {
            chip.addEventListener('click', function () {
                const input = document.getElementById('promoCodeInput');
                if (input) {
                    input.value = this.dataset.code || '';
                    promoForm.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
                }
            });
        });
    }

    // Multi-Image Gallery Carousel & Lightbox (Product Detail)
    const galleryThumbs = document.getElementById('productGalleryThumbs');
    const mainProductImg = document.getElementById('mainProductImg');
    if (mainProductImg) {
        const thumbButtons = galleryThumbs ? Array.from(galleryThumbs.querySelectorAll('.gallery-thumb-btn')) : [];
        const counterPill = document.getElementById('galleryCounterPill');
        const prevBtn = document.getElementById('galleryPrevBtn');
        const nextBtn = document.getElementById('galleryNextBtn');
        let activeIdx = 0;

        function setGalleryIndex(idx) {
            if (thumbButtons.length === 0) return;
            activeIdx = (idx + thumbButtons.length) % thumbButtons.length;
            const targetBtn = thumbButtons[activeIdx];
            thumbButtons.forEach(function (b) { b.classList.remove('active'); });
            targetBtn.classList.add('active');
            mainProductImg.src = targetBtn.dataset.imgSrc;
            if (counterPill) counterPill.textContent = `${activeIdx + 1} / ${thumbButtons.length}`;
        }

        if (galleryThumbs && thumbButtons.length > 0) {
            galleryThumbs.addEventListener('click', function (e) {
                const btn = e.target.closest('.gallery-thumb-btn');
                if (!btn) return;
                const idx = thumbButtons.indexOf(btn);
                if (idx >= 0) setGalleryIndex(idx);
            });
        }

        if (prevBtn) {
            prevBtn.addEventListener('click', function (e) {
                e.stopPropagation();
                setGalleryIndex(activeIdx - 1);
            });
        }
        if (nextBtn) {
            nextBtn.addEventListener('click', function (e) {
                e.stopPropagation();
                setGalleryIndex(activeIdx + 1);
            });
        }

        mainProductImg.addEventListener('click', function () {
            const modalEl = document.getElementById('productLightboxModal');
            const lbImg = document.getElementById('lightboxImg');
            const lbCap = document.getElementById('lightboxCaption');
            if (!modalEl || !lbImg) return;
            lbImg.src = mainProductImg.src;
            if (lbCap && thumbButtons[activeIdx]) {
                lbCap.textContent = thumbButtons[activeIdx].dataset.caption || mainProductImg.alt;
            }
            bootstrap.Modal.getOrCreateInstance(modalEl).show();
        });
    }

    // Lazy loading for data-src images
    const images = document.querySelectorAll('img[data-src]');
    if (images.length > 0 && 'IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver(function (entries, observer) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.removeAttribute('data-src');
                    observer.unobserve(img);
                }
            });
        });
        images.forEach(function (img) { imageObserver.observe(img); });
    }
});

// Sleek Toast Notification Helper
function showNotification(message, type = 'info', action = null) {
    const stack = document.getElementById('toastStack');
    if (!stack) return;

    const toast = document.createElement('div');
    const typeClass = type === 'warning' ? 'toast-warning'
        : type === 'danger' ? 'toast-danger'
        : type === 'info' ? 'toast-info'
        : '';
    toast.className = `smooth-toast ${typeClass}`.trim();

    const textSpan = document.createElement('span');
    textSpan.className = 'small fw-medium';
    textSpan.textContent = message;
    toast.appendChild(textSpan);

    if (action && action.label) {
        const btn = document.createElement(action.onClick ? 'button' : 'a');
        if (action.onClick) {
            btn.type = 'button';
            btn.addEventListener('click', function () {
                dismissToast(toast);
                action.onClick();
            });
        } else {
            btn.href = action.url || '#';
        }
        btn.className = 'btn btn-sm btn-outline-success py-0 px-2 text-nowrap';
        btn.textContent = action.label;
        toast.appendChild(btn);
    }

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'btn-close btn-close-sm';
    closeBtn.setAttribute('aria-label', 'Close');
    closeBtn.addEventListener('click', function () { dismissToast(toast); });
    toast.appendChild(closeBtn);

    stack.appendChild(toast);
    requestAnimationFrame(function () { toast.classList.add('show'); });
    setTimeout(function () { dismissToast(toast); }, 3400);
}

function dismissToast(toast) {
    if (!toast || !toast.parentNode) return;
    toast.classList.remove('show');
    setTimeout(function () {
        if (toast.parentNode) toast.remove();
    }, 280);
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
