/*
 * Name: Niannian Yang
 * Date: December 2, 2025
 * Section: CSE 154 AB
 *
 * This is the JS to implement the UI for the login page (login.html).
 * It handles user login, including form submission,
 * error handling, and remembering the username if requested.
 */
"use strict";
(function() {
  window.addEventListener("load", init);

  const LOGIN_URL = "/api/login";

  /**
   * sets up necessary functionality when page loads
   */
  function init() {
    id("loginform").addEventListener("submit", handleLogin);
    loadSavedUsername();
  }

  /**
   * Loads the saved username from localStorage if it exists
   */
  function loadSavedUsername() {
    let savedUsername = localStorage.getItem("savedUsername");
    if (savedUsername) {
      id("username").value = savedUsername;
      id("remember").checked = true;
    }
  }

  /**
   * Handles login form submission
   * @param {Event} event - An event waiting to be handled
   */
  async function handleLogin(event) {
    event.preventDefault();
    const username = id("username").value;
    const password = id("password").value;
    const remember = id("remember").checked;
    let params = new FormData();
    params.append("username", username);
    params.append("password", password);
    try {
      let response = await fetch(LOGIN_URL, {method: "POST", body: params});
      await statusCheck(response);
      let data = await response.json();
      processLoginResponse(data, username, remember);
    } catch (err) {
      handleError();
    }
  }

  /**
   * Processes the login response
   * @param {Object} data - The response data from the server
   * @param {String} username - The username of the user
   * @param {Boolean} remember - Whether to remember the username
   */
  function processLoginResponse(data, username, remember) {
    if (remember) {
      localStorage.setItem("savedUsername", username);
    } else {
      localStorage.removeItem("savedUsername");
    }
    sessionStorage.setItem("username", data.user.username);
    sessionStorage.setItem("token", data.token);
    window.location.href = "index.html";
  }

  /**
   * Helper function to return the response's result text if successful, otherwise
   * returns the rejected Promise result with an error status and corresponding text
   * @param {object} res - response to check for success/error
   * @return {object} - valid response if response was successful, otherwise rejected
   *                    Promise result
   */
  async function statusCheck(res) {
    if (!res.ok) {
      throw new Error(await res.text());
    }
    return res;
  }

  /**
   * Handles errors from fetch requests by displaying error message on page
   */
  function handleError() {
    let form = id("loginform");
    let existingError = qs(".error-message");
    if (existingError) {
      existingError.remove();
    }
    let errorMsg = document.createElement("p");
    errorMsg.classList.add("error-message");
    errorMsg.textContent = "Login failed. Please check your username and password.";
    form.appendChild(errorMsg);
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