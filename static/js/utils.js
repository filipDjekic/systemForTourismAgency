/*
 * Utility functions for the seminarski client side scripts.
 *
 * These helpers provide convenient ways to read cookies and
 * manipulate the DOM.  They are shared across different pages.
 */

/**
 * Retrieve the value of a cookie by name.  Returns ``null`` if the
 * cookie is not present.
 *
 * @param {string} name The cookie name
 * @returns {string|null}
 */
function getCookie(name) {
    const cookies = document.cookie.split(';');
    for (const cookie of cookies) {
        const [cookieName, cookieValue] = cookie.trim().split('=');
        if (cookieName === name) {
            return decodeURIComponent(cookieValue);
        }
    }
    return null;
}

/**
 * Set a cookie with an optional expiration in days.
 *
 * @param {string} name The cookie name
 * @param {string} value The cookie value
 * @param {number} [days] How long the cookie should persist
 */
function setCookie(name, value, days) {
    let expires = '';
    if (days) {
        const d = new Date();
        d.setTime(d.getTime() + days * 24 * 60 * 60 * 1000);
        expires = '; expires=' + d.toUTCString();
    }
    document.cookie = name + '=' + encodeURIComponent(value) + expires + '; path=/';
}

/**
 * Delete a cookie by name by setting its expiry in the past.
 *
 * @param {string} name The cookie name
 */
function deleteCookie(name) {
    setCookie(name, '', -1);
}