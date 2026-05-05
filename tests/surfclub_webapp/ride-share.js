/*
 * Name: Grégoire Martin-Guerre
 * Date: October 21, 2025
 * Section: CSE 154 AD
 *
 * This is the JS to implement the UI for the ride share page (ride-share.html).
 * It fetches and displays upcoming events from the API,
 * allows users to reserve spots in cars, cancel reservations,
 * and filter events based on type.
 */
"use strict";
(function() {
  window.addEventListener("load", init);

  let currentUser = null;

  /**
   * sets up necessary functionality when page loads
   */
  function init() {
    qsa("div.car button").forEach(element => {
      element.addEventListener("click", reserveSpot);
    });
    qsa(".location-button").forEach(element => {
      element.addEventListener("click", toggleSurfSpotInfo);
    });
    qs("#filtering-pop-up button").addEventListener("click", applyFilters);
    fetchUserAndEvents();
    window.addEventListener("click", closeSubmitOnClickOutside);
  }

  /**
   * Applies the selected filters to hide events that match the selected types.
   */
  function applyFilters() {
    let selectedFilters = [];
    qsa("input[type=checkbox]").forEach(checkbox => {
      if (checkbox.checked) {
        selectedFilters.push(checkbox.value);
      }
    });
    qsa(".event").forEach(event => {
      if (!selectedFilters.includes(event.classList[1])) {
        event.classList.add("hidden");
      } else {
        event.classList.remove("hidden");
      }
    });
  }

  /**
   * Fetches user information to know who is making reservations.
   * If fetching fails, shows an error message and do not show events.
   */
  async function fetchUserAndEvents() {
    try {
      const sessionToken = sessionStorage.getItem("token");
      let userRes = await fetch("/api/user-info", {
        method: "GET",
        headers: {
          "authorization": `Bearer ${sessionToken}`
        }
      });
      await statusCheck(userRes);
      currentUser = await userRes.json();
      if (!currentUser) {
        throw new Error("No user logged in");
      }
      await fetchEvents();
    } catch (err) {
      handleFetchError(err);
    }
  }

  /**
   * Fetches the events from the API and populates the page.
   */
  async function fetchEvents() {
    try {
      let response = await fetch("/api/events");
      await statusCheck(response);
      let data = await response.json();
      populateEvents(data.events);
    } catch (err) {
      handleFetchError(err);
    }
  }

  /**
   * Populates the main element with event sections.
   * @param {Object[]} events - Array of event objects from the API.
   */
  function populateEvents(events) {
    let main = qs("main");

    let existingEvents = main.querySelectorAll(".event");
    existingEvents.forEach(element => element.remove());

    for (let event of events) {
      let eventSection = createEventElement(event);
      main.appendChild(eventSection);
    }
  }

  /**
   * Creates an event section element.
   * @param {Object} event - The event data object.
   * @returns {HTMLElement} The constructed section element.
   */
  function createEventElement(event) {
    let section = document.createElement("section");
    section.id = event.id;
    section.classList.add("event");
    section.classList.add(event.type);

    let infoDiv = document.createElement("div");
    infoDiv.classList.add("event-info");

    let h2 = document.createElement("h2");
    h2.textContent = event.eventName;
    infoDiv.appendChild(h2);

    if (event.type === "surfday") {
      let locBtn = createLocationIconElement();
      infoDiv.appendChild(locBtn);
    }
    section.appendChild(infoDiv);

    let selectionDiv = document.createElement("div");
    selectionDiv.classList.add("selection-and-info-surfspot");
    appendCarsElements(event.cars, selectionDiv);

    if (event.type === "surfday" && event.spotInfo) {
      let spotInfoDiv = createSpotInfoElement(event.location, event.spotInfo);
      selectionDiv.appendChild(spotInfoDiv);
    }
    section.appendChild(selectionDiv);
    return section;
  }

  /**
   * Creates a location icon button element.
   * @returns {HTMLElement} The location icon button element.
   */
  function createLocationIconElement() {
    let locBtn = document.createElement("button");
    locBtn.classList.add("location-button");
    let icon = document.createElement("img");
    icon.classList.add("icon");
    icon.src = "icons/icon-location-pin.svg";
    icon.alt = "Icon Location Pin";
    locBtn.appendChild(icon);
    locBtn.addEventListener("click", toggleSurfSpotInfo);
    return locBtn;
  }

  /**
   * Appends car elements to the given div.
   * @param {Array} cars - array of car objects
   * @param {HTMLElement} div - the div to append car elements to
   */
  function appendCarsElements(cars, div) {
    if (cars.length === 0) {
      let noCarP = document.createElement("p");
      noCarP.classList.add("no-car");
      noCarP.textContent = "No car registered";
      div.appendChild(noCarP);
    } else {
      for (let car of cars) {
        let carDiv = createCarElement(car);
        div.appendChild(carDiv);
      }
    }
  }

  /**
   * Creates a car element with spot buttons.
   * @param {Object} car - The car data object.
   * @returns {HTMLElement} The constructed car div.
   */
  function createCarElement(car) {
    let carDiv = document.createElement("div");
    carDiv.classList.add("car");
    let carImg = createCarImgElement();
    carDiv.appendChild(carImg);

    const spotClasses = ["first-spot", "second-spot", "third-spot", "fourth-spot"];
    const maxSpots = car.capacity - 1;
    let spotCount = Math.min(car.carSpots.length, maxSpots);
    for (let i = 0; i < spotCount; i++) {
      let spotData = car.carSpots[i];
      let btn = document.createElement("button");
      setBtnAttributes(btn, car, spotData, spotClasses, i);

      if (spotData.status === "available") {
        btn.classList.add("non-selected-spot");
        btn.addEventListener("click", reserveSpot);
        btn.classList.add("available-spot");
      } else {
        btn.classList.add("selected-spot");
        appendUserInfoToSpot(btn, spotData);
        btn.addEventListener("mouseenter", showUserInfo);
        btn.addEventListener("mouseleave", hideUserInfo);
        if (currentUser && currentUser.username === spotData.passenger) {
          btn.addEventListener("dblclick", cancelReservation);
        }
      }
      carDiv.appendChild(btn);
    }
    return carDiv;
  }

  /**
   * Sets attributes for a spot button.
   * @param {HTMLElement} btn - The button element to set attributes on.
   * @param {Object} car - The car data object.
   * @param {Object} spotData - The spot data object.
   * @param {string[]} spotClasses - Array of CSS classes for spots.
   * @param {number} i - The index of the spot in the car.
   */
  function setBtnAttributes(btn, car, spotData, spotClasses, i) {
    btn.id = spotData.id;
    btn.classList.add(spotClasses[i]);

    btn.dataset.eventId = car.eventId;
    btn.dataset.carOwner = car.owner;
    btn.dataset.spotNumber = i + 1;
  }

  /**
   * Creates an image element for the car.
   * @returns {HTMLElement} The car image element.
   */
  function createCarImgElement() {
    let carImg = document.createElement("img");
    carImg.src = "img/car.png";
    carImg.alt = "Image of a car with slot selection on it";
    return carImg;
  }

  /**
   * Appends user info (image and name) to a reserved spot button.
   * @param {HTMLElement} btn - the spot button element
   * @param {Object} spotData - the spot data object
   */
  function appendUserInfoToSpot(btn, spotData) {
    let passenger = spotData.passenger;
    let passengerImg = document.createElement("img");
    passengerImg.src = "img/pp/" + passenger + ".jpg";
    passengerImg.alt = "Photo of the user who reserved this spot";
    if (spotData.status === "approved") {
      btn.classList.add("approved-spot");
    } else if (spotData.status === "pending") {
      btn.classList.add("pending-spot");
    }
    btn.appendChild(passengerImg);

    let infoDiv = document.createElement("div");
    infoDiv.classList.add("username-display");
    infoDiv.classList.add("hidden");
    infoDiv.textContent = passenger;
    btn.appendChild(infoDiv);
  }

  /**
   * Creates the surf spot info div.
   * @param {string} locationName - Name of the location.
   * @param {Object} spotInfo - The spot info object from API.
   * @returns {HTMLElement} The constructed info div.
   */
  function createSpotInfoElement(locationName, spotInfo) {
    let div = document.createElement("div");
    div.classList.add("info-surfspot", "hidden");

    let h3 = document.createElement("h3");
    h3.textContent = "Surf Spot information : " + locationName;
    div.appendChild(h3);

    let mapDiv = getMapDivElement(locationName);
    div.appendChild(mapDiv);

    div.appendChild(createDataParam("Ability level", spotInfo.abilityLevel));
    div.appendChild(createDataParam("Bottom", spotInfo.bottom));
    div.appendChild(createDataParam("Crowd factor", spotInfo.crowdFactor));
    div.appendChild(createDataParam("Spot rating", spotInfo.spotRating));

    return div;
  }

  /**
   * Creates a Google Map div element centered on the given location.
   * @param {string} locationName - The name of the location.
   * @returns {HTMLElement} The Google Map div element.
   */
  function getMapDivElement(locationName) {
    let mapDiv = document.createElement("div");
    mapDiv.classList.add("google-map-api");

    const centerCoords = getSpotCoordinates(locationName);
    const westportCoords = getSpotCoordinates("Westport");
    const crescentCoords = getSpotCoordinates("Crescent");

    if (centerCoords) {
      const map = document.createElement("gmp-map");
      map.setAttribute("center", `${centerCoords.lat},${centerCoords.lng}`);
      map.setAttribute("zoom", "10");
      map.setAttribute("map-id", "90b0dde86dd86e315db5b4dd");

      if (westportCoords) {
        const westportMarker = createAdvancedMarker(westportCoords, "Westport");
        map.appendChild(westportMarker);
      }

      if (crescentCoords) {
        const crescentMarker = createAdvancedMarker(crescentCoords, "Crescent");
        map.appendChild(crescentMarker);
      }
      mapDiv.appendChild(map);
    } else {
      mapDiv.textContent = "Location coordinates not found.";
    }

    return mapDiv;
  }

  /**
   * Returns the coordinates (latitude and longitude) for a given surf spot.
   * @param {string} locationName - The name of the surf spot.
   * @returns {{lat: number, lng: number}} The coordinates object (latitude and longitude).
   */
  function getSpotCoordinates(locationName) {
    if (locationName === "Westport") {
      return {lat: 46.890771, lng: -124.129640};
    } else if (locationName === "Crescent") {
      return {lat: 48.161300, lng: -123.710800};
    }
    return null;
  }

  /**
   * Creates a Google Maps advanced marker3000 element.
   * @param {{lat: number, lng: number}} coords - The coordinates for the marker.
   * @param {string} title - The title for the marker.
   * @returns {HTMLElement} The advanced marker element.
   */
  function createAdvancedMarker(coords, title) {
    const marker = document.createElement("gmp-advanced-marker");
    marker.setAttribute("position", `${coords.lat}, ${coords.lng}`);
    marker.setAttribute("title", title);

    const img = document.createElement("img");
    img.classList.add("flag-icon");
    img.src = "icons/icon-location-pin.svg";

    marker.appendChild(img);
    return marker;
  }

  /**
   * Helper to create a paragraph with a span for label.
   * @param {string} label - The label text.
   * @param {string} value - The value text.
   * @returns {HTMLElement} The paragraph element.
   */
  function createDataParam(label, value) {
    let paragraph = document.createElement("p");
    let span = document.createElement("span");
    span.textContent = label + ":";
    paragraph.appendChild(span);
    paragraph.append(" " + value);
    return paragraph;
  }

  /**
   * Reserves a spot when clicked.
   * Adds a submit button to confirm reservation.
   */
  function reserveSpot() {
    if (!isUserAlreadyRegisteredInEvent(this) && this.classList.contains("non-selected-spot")) {
      this.removeEventListener("click", reserveSpot);

      let submitBtn = document.createElement("div");
      submitBtn.textContent = "Submit";
      submitBtn.id = "submit-btn";

      submitBtn.addEventListener("click", (event) => {
        event.stopPropagation();
        makeReservationRequest(this, submitBtn);
      });

      this.appendChild(submitBtn);
    }
  }

  /**
   * Sends the reservation request to the API.
   * @param {HTMLElement} spotBtn - The button for the spot.
   * @param {HTMLElement} submitBtn - The submit button to remove.
   */
  async function makeReservationRequest(spotBtn, submitBtn) {
    try {
      let params = new FormData();
      params.append("eventId", spotBtn.dataset.eventId);
      params.append("passenger", currentUser.username);
      params.append("eventName", getEventNameFromId(spotBtn.dataset.eventId));
      params.append("carOwner", spotBtn.dataset.carOwner);
      params.append("spotNumber", spotBtn.dataset.spotNumber);

      let response = await fetch("/api/rideshare/request", {
        method: "POST",
        body: params
      });

      await statusCheck(response);
      let result = await response.json();
      if (result.success) {
        showSuccessRequestMessage(spotBtn, result.message);
        submitBtn.remove();
        fillSpotWithUserInfo(spotBtn);
      }
    } catch (err) {
      submitBtn.remove();
      spotBtn.addEventListener("click", reserveSpot);
      handleFetchError(err);
    }
  }

  /**
   * Removes the submit button if the user clicks outside of it
   * @param {Event} event - the click event
   */
  function closeSubmitOnClickOutside(event) {
    let popUp = id("submit-btn");
    if (popUp && !popUp.contains(event.target) && !spotContains(event.target)) {
      let btn = popUp.parentNode;
      rm(popUp);
      btn.addEventListener("click", reserveSpot);
    }
  }

  /**
   * Checks if any spot contains the target element.
   * @param {EventTarget} target - the target element
   * @returns {boolean} true if a spot contains the target, false otherwise
   */
  function spotContains(target) {
    let spots = qsa("div.car button");
    for (let spot of spots) {
      if (spot.contains(target)) {
        return true;
      }
    }
    return false;
  }

  /**
   * Fills the spot button with user info after reservation.
   * @param {HTMLElement} spotBtn - the spot button element
   */
  function fillSpotWithUserInfo(spotBtn) {
    spotBtn.classList.remove("non-selected-spot");
    spotBtn.classList.add("selected-spot");
    spotBtn.classList.add("pending-spot");

    const img = document.createElement("img");
    img.src = "img/pp/" + currentUser.username + ".jpg";
    img.alt = "Photo of the user who reserved this spot";
    spotBtn.appendChild(img);

    giveUsernameDisplay.call(spotBtn);

    spotBtn.addEventListener("mouseenter", showUserInfo);
    spotBtn.addEventListener("mouseleave", hideUserInfo);
    spotBtn.addEventListener("dblclick", cancelReservation);
  }

  /**
   * Shows a success message after reservation request.
   * @param {HTMLElement} btn - the button that was pressed
   * @param {string} message - the success message to display
   */
  function showSuccessRequestMessage(btn, message) {
    let msgParagraph = document.createElement("p");
    msgParagraph.textContent = message;
    msgParagraph.classList.add("success-message");
    btn.parentNode.parentNode.appendChild(msgParagraph);
    const timeoutDuration = 3000;
    setTimeout(() => {
      msgParagraph.remove();
    }, timeoutDuration);
  }

  /**
   * Checks if the current user is already registered in the event.
   * @param {HTMLElement} btn - the button that was pressed
   * @returns {boolean} true if the user is already registered, false otherwise
   */
  function isUserAlreadyRegisteredInEvent(btn) {
    let eventSection = btn.closest(".event");
    let existingSpots = eventSection.querySelectorAll(".username-display");

    for (let spotDisplay of existingSpots) {
      if (spotDisplay.textContent === currentUser.username) {
        return true;
      }
    }
    return false;
  }

  /**
   * Cancels the reservation of a spot when double-clicked.
   */
  async function cancelReservation() {
    let spotBtn = this;
    try {
      let params = new FormData();
      params.append("requestId", spotBtn.id);
      let response = await fetch("/api/rideshare/cancel", {
        method: "POST",
        body: params
      });

      await statusCheck(response);
      let result = await response.json();
      if (result.success) {
        processReservationCancellation(spotBtn);
        showSuccessRequestMessage(spotBtn, result.message);
      }
    } catch (err) {
      handleFetchError(err);
    }
  }

  /**
   * Processes the reservation cancellation UI changes.
   * @param {HTMLElement} spotBtn - the spot button element
   */
  function processReservationCancellation(spotBtn) {
    spotBtn.classList.remove("selected-spot");
    spotBtn.classList.remove("pending-spot");
    spotBtn.classList.remove("approved-spot");
    spotBtn.classList.add("non-selected-spot");

    spotBtn.innerHTML = "";
    spotBtn.removeEventListener("mouseenter", showUserInfo);
    spotBtn.removeEventListener("mouseleave", hideUserInfo);
    spotBtn.removeEventListener("dblclick", cancelReservation);
    spotBtn.addEventListener("click", reserveSpot);
  }

  /**
   * Adds a div showing the user name of the one that reserved the spot.
   */
  function giveUsernameDisplay() {
    let infoDiv = document.createElement("div");
    infoDiv.classList.add("username-display");

    if (currentUser && currentUser.username) {
      infoDiv.textContent = currentUser.username;
    } else {
      infoDiv.textContent = "Me";
    }

    this.appendChild(infoDiv);
  }

  /**
   * Shows the user name display.
   */
  function showUserInfo() {
    let display = this.querySelector(".username-display");
    if (display) {
      display.classList.remove("hidden");
    }
  }

  /**
   * Hides the user name display.
   */
  function hideUserInfo() {
    let display = this.querySelector(".username-display");
    if (display) {
      display.classList.add("hidden");
    }
  }

  /**
   * Toggles the visibility of the surf spot information section.
   */
  function toggleSurfSpotInfo() {
    let parentSection = this.parentNode.parentNode;
    let infoDiv = parentSection.querySelector(".info-surfspot");
    if (infoDiv) {
      infoDiv.classList.toggle("hidden");
    }
  }

  // Tools Functions
  /**
   * Gets the event name from its ID.
   * @param {string} eventId - the event ID.
   * @returns {string} - the event name.
   */
  function getEventNameFromId(eventId) {
    let eventSection = id(eventId);
    let eventName = eventSection.querySelector("h2").textContent;
    return eventName;
  }

  /**
   * Handles fetch errors by displaying an alert (or custom error UI).
   */
  function handleFetchError() {
    const errorSection = id("error");
    errorSection.classList.remove("hidden");
  }

  /**
   * Checks the response status of a fetch request.
   * @param {Response} res - fetch response object.
   * @returns {Response} - the original response object if successful.
   */
  async function statusCheck(res) {
    if (!res.ok) {
      throw new Error(await res.text());
    }
    return res;
  }

  /**
   * Removes the specified element from the DOM.
   * @param {*} element - the element to remove.
   */
  function rm(element) {
    if (element && element.parentNode) {
      element.parentNode.removeChild(element);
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

  /**
   * Returns the array of elements that match the given CSS selector.
   * @param {string} query - CSS query selector
   * @returns {object[]} array of DOM objects matching the query.
   */
  function qsa(query) {
    return document.querySelectorAll(query);
  }
})();