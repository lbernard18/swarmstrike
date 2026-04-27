/*
 * Name: Niannian Yang
 * Date: November 2, 2025
 * Section: CSE 154 AB
 *
 * This is the JS to implement the UI for the Index page (index.html).
 * It fetches and displays upcoming events from the API,
 * manages navigation based on user login state, and handles error scenarios.
 */
"use strict";

(function() {
  window.addEventListener("load", init);

  const HOMEPAGE_ITEMS_URL = "/api/homepage-items";

  /**
   * Sets up necessary functionality when page loads
   */
  function init() {
    checkLoginState();
    setupNavigation();
    fetchHomepageItems();
  }

  /**
   * Fetches homepage items (events and announcements) from the API.
   */
  async function fetchHomepageItems() {
    try {
      let response = await fetch(HOMEPAGE_ITEMS_URL);
      await statusCheck(response);
      let data = await response.json();
      handleHomepageResponse(data);
    } catch (err) {
      handleError(err);
    }
  }

  /**
   * Handles the homepage items response
   * @param {object} data - The homepage data from API
   */
  function handleHomepageResponse(data) {
    if (data.upcomingEvents) {
      populateEvents(data.upcomingEvents);
    }
  }

  /**
   * Populates the events section with fetched data.
   * @param {Array} events - List of upcoming events.
   */
  function populateEvents(events) {
    let container = qs(".event-content");
    if (container) {
      container.textContent = "";
      let list = document.createElement("div");
      list.classList.add("event-list");
      for (let i = 0; i < events.length; i++) {
        let card = createEventCard(events[i]);
        list.appendChild(card);
      }
      container.appendChild(list);
    }
  }

  /**
   * Creates an event card element
   * @param {object} event - The event data object
   * @return {HTMLElement} The created event card element
   */
  function createEventCard(event) {
    let card = document.createElement("div");
    card.classList.add("event-card");
    let title = document.createElement("h3");
    title.textContent = event.eventName;
    let date = document.createElement("p");
    date.textContent = "Date: " + event.date + " Time: " + event.time;
    let loc = document.createElement("p");
    loc.textContent = "Location: " + event.location;
    card.appendChild(title);
    card.appendChild(date);
    card.appendChild(loc);
    return card;
  }

  /**
   * Checks if the user is logged in using sessionStorage.
   */
  function checkLoginState() {
    let username = sessionStorage.getItem("username");
    let isLoggedIn = username !== null && username !== undefined;
    if (isLoggedIn) {
      showLoggedInContent();
    } else {
      showLoggedOutContent();
    }
  }

  /**
   * Shows event content for logged-in users
   */
  function showLoggedInContent() {
    let eventContent = qs(".event-content");
    let loginPrompt = id("event-login-prompt");
    if (eventContent) {
      eventContent.classList.remove("hidden");
      let footerP = qs("footer>p");
      if (footerP) {
        footerP.classList.add("hidden");
      }
    }
    if (loginPrompt) {
      loginPrompt.classList.add("hidden");
    }
  }

  /**
   * Shows content for logged-out users
   */
  function showLoggedOutContent() {
    let eventContent = qs(".event-content");
    let loginPrompt = id("event-login-prompt");
    if (eventContent) {
      eventContent.classList.add("hidden");
    }
    if (loginPrompt) {
      loginPrompt.classList.remove("hidden");
    }
  }

  /**
   * Sets up navigation links and login button based on login state
   */
  function setupNavigation() {
    let username = sessionStorage.getItem("username");
    let rideshareLink = id("rideshare-link");
    let boardsLink = id("boards-link");
    let loginBtn = qs(".login-btn");
    if (username) {
      enableLink(rideshareLink);
      enableLink(boardsLink);
      updateLoginButton(loginBtn, username);
    } else {
      if (rideshareLink) {
        rideshareLink.addEventListener("click", redirectToLogin);
      }
      if (boardsLink) {
        boardsLink.addEventListener("click", redirectToLogin);
      }
    }
  }

  /**
   * Redirects user to login page
   * @param {Event} evt - The click event
   */
  function redirectToLogin(evt) {
    evt.preventDefault();
    window.location.href = "login.html";
  }

  /**
   * Enables a navigation link for logged-in users
   * @param {HTMLElement} link - The link element to enable.
   */
  function enableLink(link) {
    if (link) {
      link.style.pointerEvent = "auto";
      link.style.opacity = "1";
    }
  }

  /**
   * Updates login button to account button for logged-in users
   * @param {HTMLElement} loginBtn - The login button element.
   * @param {string} username - The username of the logged-in user.
   */
  function updateLoginButton(loginBtn, username) {
    if (loginBtn) {
      loginBtn.textContent = "";
      let img = document.createElement("img");
      img.src = "img/pp/" + username + ".jpg";
      img.alt = "Account";
      img.id = "profile-photo";
      img.classList.add("account-img");
      loginBtn.appendChild(img);
      loginBtn.classList.remove("login-btn");
      loginBtn.href = "account.html";
      loginBtn.classList.add("account-btn");
    }
  }

  /**
   * Helper function to return the response's result text if successful, otherwise
   * returns the rejected Promise result with an error status and corresponding text
   * @param {object} res - response to check for success/error
   * @return {object} - valid response if response was successful, otherwise rejected
   * Promise result
   */
  async function statusCheck(res) {
    if (!res.ok) {
      throw new Error(await res.text());
    }
    return res;
  }

  /**
   * Handles errors from fetch requests
   */
  function handleError() {
    let container = qs("main");
    if (container) {
      let existingError = qs(".error-message");
      if (existingError) {
        existingError.remove();
      }
      let errorMsg = document.createElement("p");
      errorMsg.classList.add("error-message");
      errorMsg.textContent = "Failed to load content. Please refresh the page.";
      container.insertBefore(errorMsg, container.firstChild);
    }
  }

  /**
   * Returns the element that has the ID attribute with the specified value.
   * @param {string} id - element ID.
   * @returns {object} - DOM object associated with id.
   */
  function id(id) {
    return document.getElementById(id);
  }

  /**
   * Returns first element matching selector.
   * @param {string} selector - CSS query selector.
   * @returns {object} - DOM object associated selector.
   */
  function qs(selector) {
    return document.querySelector(selector);
  }
})();