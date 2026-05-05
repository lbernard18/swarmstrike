/*
 * Name: Niannian Yang
 * Date: December 4, 2025
 * Section: CSE 154 AB
 *
 * This is the JS to implement the UI for the account page (account.html).
 * It fetches and displays user information and their reservations,
 * allows profile picture upload, and handles logout functionality.
 */
"use strict";

(function() {
  window.addEventListener("load", init);

  const USER_INFO_URL = "/api/user-info";
  const RESERVATIONS_URL = "/api/user-reservations";
  const UPLOAD_PROFILE_URL = "/api/upload-profile-picture";

  /**
   * Sets up necessary functionality when page loads
   */
  function init() {
    fetchUserInfo();
    fetchUserReservations();
    setupProfilePictureUpload();
    setupLogout();
  }

  /**
   * Sets up the logout button functionality
   */
  function setupLogout() {
    let logoutBtn = id("logout-btn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", handleLogout);
    }
  }

  /**
   * Handles the logout action
   */
  function handleLogout() {
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("username");
    window.location.href = "login.html";
  }

  /**
   * Sets up the profile picture upload functionality
   */
  function setupProfilePictureUpload() {
    let uploadBtn = id("upload-btn");
    let fileInput = id("file-input");

    if (uploadBtn && fileInput) {
      uploadBtn.addEventListener("click", function() {
        fileInput.click();
      });

      fileInput.addEventListener("change", handleFileSelect);
    }
  }

  /**
   * Handles file selection and uploads the profile picture
   * @param {Event} event - The change event from file input
   */
  async function handleFileSelect(event) {
    let file = event.target.files[0];
    if (!file) {
      throw new Error("No file selected");
    }
    let token = sessionStorage.getItem("token");
    if (!token) {
      window.location.href = "login.html";
      throw new Error("No authentication token found");
    }
    let formData = new FormData();
    formData.append("profilePicture", file);
    try {
      let response = await fetch(UPLOAD_PROFILE_URL, {
        method: "POST",
        headers: {
          "Authorization": "Bearer " + token
        },
        body: formData
      });
      await statusCheck(response);
      let data = await response.json();
      if (data.success) {
        setProfilePhoto(data);
      }
    } catch (err) {
      handleError();
    }
  }

  /**
   * Sets the profile photo on the page
   * @param {object} data - The user data containing profile picture URL
   */
  function setProfilePhoto(data) {
    let profilePhoto = id("profile-photo");
    if (profilePhoto && data.profilePicture) {
      profilePhoto.src = data.profilePicture;
      profilePhoto.alt = "Profile picture of " + data.username;
    }
  }

  /**
   * Fetches user information from the API
   */
  async function fetchUserInfo() {
    let token = sessionStorage.getItem("token");
    if (!token) {
      window.location.href = "login.html";
    } else {
      try {
        let response = await fetch(USER_INFO_URL, {
          headers: {
            "Authorization": "Bearer " + token
          }
        });
        await statusCheck(response);
        let user = await response.json();
        displayUserInfo(user);
      } catch (err) {
        handleError();
      }
    }
  }

  /**
   * Displays user information on the page
   * @param {object} user - The user data object
   */
  function displayUserInfo(user) {
    let usernameDisplay = id("username");
    let emailDisplay = id("user-email");
    let profilePhoto = id("profile-photo");
    if (usernameDisplay) {
      usernameDisplay.textContent = user.username;
    }
    if (emailDisplay) {
      emailDisplay.textContent = user.email;
    }
    if (profilePhoto && user.profilePicture) {
      profilePhoto.src = user.profilePicture;
    }
  }

  /**
   * Fetches user reservations from the API
   */
  async function fetchUserReservations() {
    let token = sessionStorage.getItem("token");
    if (token) {
      try {
        let response = await fetch(RESERVATIONS_URL, {
          headers: {
            "Authorization": "Bearer " + token
          }
        });
        await statusCheck(response);
        let data = await response.json();
        displayReservations(data);
      } catch (err) {
        handleError();
      }
    }
  }

  /**
   * Displays reservations data on the page
   * @param {object} data - The reservations data object
   */
  function displayReservations(data) {
    clearTransactions();
    let today = getToday();
    let boardCounts = displayBoardReservations(data.reservations, today);
    let rideCount = displayRideRequests(data.rideShareRequests);
    updateEmptyStates(boardCounts.current + rideCount, boardCounts.previous);
  }

  /**
   * Clears the transaction lists
   */
  function clearTransactions() {
    id("current-transactions").textContent = "";
    id("previous-transactions").textContent = "";
  }

  /**
   * Gets today's date with time set to 00:00:00
   * @return {Date} Today's date
   */
  function getToday() {
    let today = new Date();
    today.setHours(0, 0, 0, 0);
    return today;
  }

  /**
   * Displays board reservations and returns counts
   * @param {Array} reservations - List of reservations
   * @param {Date} today - Today's date
   * @return {object} Counts of current and previous reservations
   */
  function displayBoardReservations(reservations, today) {
    let counts = {current: 0, previous: 0};
    if (reservations && reservations.length > 0) {
      id("total-boards").textContent = reservations.length;
      for (let reservation of reservations) {
        let isCurrent = new Date(reservation.endDate) >= today;
        let div = createBoardTransaction(reservation, isCurrent);
        if (isCurrent) {
          id("current-transactions").appendChild(div);
          counts.current++;
        } else {
          id("previous-transactions").appendChild(div);
          counts.previous++;
        }
      }
    } else {
      id("total-boards").textContent = "0";
    }
    return counts;
  }

  /**
   * Displays ride requests and returns count
   * @param {Array} requests - List of ride requests
   * @return {number} Count of ride requests
   */
  function displayRideRequests(requests) {
    let count = 0;
    if (requests && requests.length > 0) {
      id("total-rides").textContent = requests.length;
      for (let ride of requests) {
        id("current-transactions").appendChild(createRideTransaction(ride));
        count++;
      }
    } else {
      id("total-rides").textContent = "0";
    }
    return count;
  }

  /**
   * Updates the visibility of empty state messages
   * @param {number} currentCount - Number of current transactions
   * @param {number} previousCount - Number of previous transactions
   */
  function updateEmptyStates(currentCount, previousCount) {
    let noCurrentMsg = id("no-current-transactions");
    let noPreviousMsg = id("no-previous-transactions");
    if (currentCount === 0) {
      noCurrentMsg.classList.remove("hidden");
    } else {
      noCurrentMsg.classList.add("hidden");
    }
    if (previousCount === 0) {
      noPreviousMsg.classList.remove("hidden");
    } else {
      noPreviousMsg.classList.add("hidden");
    }
  }

  /**
   * Creates a transaction div for a board reservation
   * @param {object} reservation - The reservation data
   * @param {boolean} isCurrent - Whether the reservation is current
   * @return {HTMLElement} The transaction div element
   */
  function createBoardTransaction(reservation, isCurrent) {
    let transactionDiv = document.createElement("div");
    transactionDiv.classList.add("transaction-item");
    transactionDiv.classList.add(isCurrent ? "current" : "previous");
    let statusText = isCurrent ? "Active" : "Completed";
    let statusClass = isCurrent ? "active" : "completed";
    let header = createTransactionHeader("Board Reservation - " +
      reservation.boardId, statusText, statusClass);
    let details = document.createElement("div");
    details.classList.add("transaction-details");
    details.appendChild(createDetailRow("Board ID:", reservation.boardId));
    details.appendChild(createDetailRow("Start Date:", formatDate(reservation.startDate)));
    details.appendChild(createDetailRow("End Date:", formatDate(reservation.endDate)));
    details.appendChild(createDetailRow("Status:", isCurrent ? "Reserved" : "Returned"));
    details.appendChild(createDetailRow("Confirmation number:", reservation.codeID));
    transactionDiv.appendChild(header);
    transactionDiv.appendChild(details);
    return transactionDiv;
  }

  /**
   * Creates a transaction div for a rideshare request
   * @param {object} ride - The ride request data
   * @return {HTMLElement} The transaction div element
   */
  function createRideTransaction(ride) {
    let transactionDiv = document.createElement("div");
    transactionDiv.classList.add("transaction-item", "current");
    let statusText = ride.status.charAt(0).toUpperCase() + ride.status.slice(1);
    let statusClass = ride.status === "pending" ? "pending" : "active";
    let header = createTransactionHeader("Rideshare - " + ride.eventName, statusText, statusClass);
    let details = document.createElement("div");
    details.classList.add("transaction-details");
    details.appendChild(createDetailRow("Event:", ride.eventName));
    details.appendChild(createDetailRow("Car Owner:", ride.carOwner));
    details.appendChild(createDetailRow("Seat Number:", ride.spotNumber));
    details.appendChild(createDetailRow("Status:", ride.status));
    transactionDiv.appendChild(header);
    transactionDiv.appendChild(details);
    return transactionDiv;
  }

  /**
   * Creates a transaction header with title and status
   * @param {string} titleText - The title text
   * @param {string} statusText - The status text
   * @param {string} statusClass - The status CSS class
   * @return {HTMLElement} The header element
   */
  function createTransactionHeader(titleText, statusText, statusClass) {
    let header = document.createElement("div");
    header.classList.add("transaction-header");
    let title = document.createElement("h3");
    title.textContent = titleText;
    let status = document.createElement("span");
    status.classList.add("transaction-status", statusClass);
    status.textContent = statusText;
    header.appendChild(title);
    header.appendChild(status);
    return header;
  }

  /**
   * Formats a date string to a readable format
   * @param {string} dateString - The date string to format
   * @return {string} The formatted date
   */
  function formatDate(dateString) {
    let date = new Date(dateString);
    let options = {year: "numeric", month: "long", day: "numeric"};
    return date.toLocaleDateString("en-US", options);
  }

  /**
   * Creates a detail row paragraph with label and value
   * @param {string} label - The label text
   * @param {string} value - The value text
   * @return {HTMLElement} The paragraph element
   */
  function createDetailRow(label, value) {
    let paragraph = document.createElement("p");
    let strong = document.createElement("strong");
    strong.textContent = label;
    paragraph.appendChild(strong);
    paragraph.appendChild(document.createTextNode(" " + value));
    return paragraph;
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
   * Handles errors from fetch requests by displaying error on page
   */
  function handleError() {
    let main = qs("main");
    if (main) {
      let existingError = qs(".error-message");
      if (existingError) {
        existingError.remove();
      }
      let errorMsg = document.createElement("p");
      errorMsg.classList.add("error-message");
      errorMsg.textContent = "Failed to load account information. Please try logging in again.";
      main.insertBefore(errorMsg, main.firstChild);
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