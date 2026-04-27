/*
 * Name: Grégoire Martin-Guerre
 * Date: November 2, 2025
 * Section: CSE 154 AD
 *
 * This is the JS to implement the UI for the board reservation page (board-reservation.html).
 * It fetches and displays available surfboards from the API,
 * allows filtering by type, volume, and date, and handles the reservation process.
 */
"use strict";
(function() {
  window.addEventListener("load", init);

  const BOARD_TYPES = ["shortboard", "longboard", "funboard", "fish", "gun"];
  let today = new Date().toISOString()
    .split("T")[0];

  /**
   * sets up necessary functionality when page loads
   */
  function init() {
    id("toggle-layout-btn").addEventListener("click", toggleLayout);
    qs("#filtering-pop-up button").addEventListener("click", applyFilter);
    window.addEventListener("click", closePopUpInfoOnClickOutside);
    fetchBoards({});
    setDatesInputConstraints(id("start-date"), id("end-date"));
  }

  /**
   * Fetches the boards from the API and populates the page.
   * @param {object} filters - Filters to apply (type, startDate, endDate).
   */
  async function fetchBoards(filters) {
    try {
      let url = "/api/boards";
      if (filters) {
        if (filters.type) {
          url += `?type=${filters.type}`;
        }
        if (filters.volume) {
          url += filters.type ?
            `&volume=${filters.volume}` :
            `?volume=${filters.volume}`;
        }
        if (filters.startDate && filters.endDate) {
          url += filters.type || filters.volume ?
            `&startDate=${filters.startDate}&endDate=${filters.endDate}` :
            `?startDate=${filters.startDate}&endDate=${filters.endDate}`;
        }
      }

      let response = await fetch(url);
      await statusCheck(response);
      let data = await response.json();
      populateBoards(data.boards);
    } catch (err) {
      handleFetchError(err);
    }
  }

  /**
   * Applies the filter based on the text input.
   * Checks if the input matches a valid board type.
   */
  function applyFilter() {
    let input = qs("#filtering-pop-up input").value.toLowerCase().trim();
    let matchedType = null;

    for (let type of BOARD_TYPES) {
      if (type.includes(input) || input.includes(type)) {
        matchedType = type;
      }
    }

    let filters = {};
    addVolumeFilters(filters);
    addDateFilters(filters);

    if (input === "") {
      fetchBoards(filters);
    } else if (matchedType) {
      filters.type = matchedType;
      fetchBoards(filters);
    } else {
      let container = id("board-stock");
      container.innerHTML = "";
      let noMatchParagraph = document.createElement("p");
      noMatchParagraph.textContent = "No matching board type found. Please try: " +
        BOARD_TYPES.join(", ");
      container.appendChild(noMatchParagraph);
    }
    id("filtering-pop-up").classList.add("hidden");
  }

  /**
   * Adds volume filters based on checked checkboxes.
   * @param {object} filters - The filters object to add volume filters to.
   */
  function addVolumeFilters(filters) {
    let choosed = qs("input[name='Volume']:checked");
    if (choosed) {
      let volumeValue = choosed.value;
      if (volumeValue === "small") {
        filters.volume = "small";
      } else if (volumeValue === "medium") {
        filters.volume = "medium";
      } else if (volumeValue === "large") {
        filters.volume = "large";
      }
    }
  }

  /**
   * Adds date filters to the filters object.
   * @param {object} filters - The filters object to add date filters to.
   */
  function addDateFilters(filters) {
    let startDateInput = id("start-date").value;
    let endDateInput = id("end-date").value;

    if (startDateInput && endDateInput) {
      filters.startDate = startDateInput;
      filters.endDate = endDateInput;
    }
  }

  /**
   * Populates the board stock section with board elements.
   * @param {Object[]} boards - Array of board objects.
   */
  function populateBoards(boards) {
    let container = id("board-stock");
    container.innerHTML = "";

    if (boards.length === 0) {
      let noMatchParagraph = document.createElement("p");
      noMatchParagraph.textContent = "No board matching the filter was found.";
      container.appendChild(noMatchParagraph);
    } else {
      for (let board of boards) {
        let boardItem = createBoardElement(board);
        container.appendChild(boardItem);
      }
    }
  }

  /**
   * Creates a board item element.
   * @param {Object} board - The board data object.
   * @returns {HTMLElement} The constructed board item div.
   */
  function createBoardElement(board) {
    let item = document.createElement("div");
    item.classList.add("board-item");

    let classicDisplay = document.createElement("div");
    classicDisplay.classList.add("board-classic-display");

    let img = document.createElement("img");
    img.src = "img/surfboards/" + board.id + ".jpg";
    img.alt = `Image of ${board.brand} ${board.type}`;

    let footer = document.createElement("div");
    footer.textContent = "Image from Unsplash with free license";
    footer.classList.add("hidden");

    let h3 = document.createElement("h3");
    h3.textContent = `${board.brand} #${board.id}`;

    classicDisplay.appendChild(img);
    classicDisplay.appendChild(footer);
    classicDisplay.appendChild(h3);

    classicDisplay.addEventListener("click", function() {
      populateAndShowDetails(this, board);
    });

    item.appendChild(classicDisplay);

    let additionalInfo = document.createElement("div");
    additionalInfo.classList.add("board-additional-info", "hidden");
    item.appendChild(additionalInfo);

    return item;
  }

  /**
   * Populates the additional info div and shows it.
   * @param {HTMLElement} triggerDiv - The .board-classic-display div that was clicked.
   * @param {Object} board - The board data object.
   */
  function populateAndShowDetails(triggerDiv, board) {
    let parent = triggerDiv.parentNode;
    let popUp = parent.querySelector(".board-additional-info");

    createContainersForDetails(popUp, board);

    if (board.available) {
      createContainersForReservationControls(popUp, board);
    } else {
      let unavailableParagraph = document.createElement("p");
      unavailableParagraph.textContent = "Currently Unavailable";
      unavailableParagraph.classList.add("unavailable");
      popUp.appendChild(unavailableParagraph);
    }

    togglePopUpVisibility(triggerDiv, popUp);
  }

  /**
   * Creates the containers for the board details inside the pop-up.
   * @param {HTMLElement} popUp - the pop-up div element.
   * @param {Object} board - the board data object.
   */
  function createContainersForDetails(popUp, board) {
    popUp.innerHTML = "";

    let img = document.createElement("img");
    img.src = "img/surfboards/" + board.id + ".jpg";
    img.alt = `Image of ${board.brand} ${board.type}`;

    let h3 = document.createElement("h3");
    h3.textContent = `${board.brand} ${board.type}`;

    let pLength = document.createElement("p");
    pLength.textContent = `Length: ${board.size}`;

    let pVolume = document.createElement("p");
    pVolume.textContent = `Volume: ${board.volume}`;

    let pDesc = document.createElement("p");
    pDesc.classList.add("description");
    pDesc.textContent = board.description;

    popUp.appendChild(img);
    popUp.appendChild(h3);
    popUp.appendChild(pLength);
    popUp.appendChild(pVolume);
    popUp.appendChild(pDesc);
  }

  /**
   * Creates the reservation controls inside the pop-up.
   * @param {HTMLElement} popUp - the pop-up div element.
   * @param {Object} board - the board data object.
   */
  function createContainersForReservationControls(popUp, board) {
    let dateContainer = document.createElement("div");
    dateContainer.classList.add("date-inputs");

    let startLabel = document.createElement("label");
    startLabel.textContent = "Start:";
    let startInput = document.createElement("input");
    startInput.type = "date";
    startInput.classList.add("start-date");
    startLabel.appendChild(startInput);

    let endLabel = document.createElement("label");
    endLabel.textContent = "End:";
    let endInput = document.createElement("input");
    endInput.type = "date";
    endInput.classList.add("end-date");
    endLabel.appendChild(endInput);

    setDatesInputConstraints(startInput, endInput);

    dateContainer.appendChild(startLabel);
    dateContainer.appendChild(endLabel);

    popUp.appendChild(dateContainer);

    let btn = document.createElement("button");
    btn.classList.add("reserve-btn");
    btn.textContent = "Reserve";
    btn.addEventListener(
      "click",
      (event) => handleReserveClick(event, board, startInput, endInput)
    );
    popUp.appendChild(btn);
  }

  /**
   * Sets the min attribute for start input to the current date.
   * Sets the min attribute for end input to the selected start date.
   * @param {HTMLInputElement} startInput - The start date input.
   * @param {HTMLInputElement} endInput - The end date input.
   */
  function setDatesInputConstraints(startInput, endInput) {
    startInput.setAttribute("min", today);
    startInput.addEventListener("change", (event) => {
      let start = event.target.value;
      endInput.setAttribute("min", start);

      let end = endInput.value;
      if (end && end < start) {
        endInput.value = "";
      }
    });
  }

  /**
   * Handles the visibility toggling and positioning of the pop-up.
   * @param {HTMLElement} triggerDiv - The clicked div.
   * @param {HTMLElement} popUp - The pop-up div to show/hide.
   */
  function togglePopUpVisibility(triggerDiv, popUp) {

    let open = qs(".board-additional-info:not(.hidden)");
    if (open) {
      open.classList.add("hidden");
    }

    popUp.classList.remove("hidden");

    let rect = triggerDiv.getBoundingClientRect();
    let top = rect.top + window.scrollY;
    let left = rect.left + window.scrollX - ((popUp.offsetWidth - triggerDiv.offsetWidth) / 2);
    const leftBoundary = 10;

    if (left < 0) {
      left = leftBoundary;
    }

    popUp.style.top = (top) + "px";
    popUp.style.left = (left) + "px";
  }

  /**
   * Toggles between grid and list layout for the board stock display.
   * @returns {void}
   */
  function toggleLayout() {
    let container = id("board-stock");
    if (!qs(".board-additional-info:not(.hidden)")) {
      if (container.classList.contains("grid-layout")) {
        container.classList.remove("grid-layout");
        container.classList.add("list-layout");
      } else {
        container.classList.remove("list-layout");
        container.classList.add("grid-layout");
      }
    }
  }

  /**
   * Handles the reservation button click flow.
   * Reserve -> Confirm -> API Call.
   * @param {Event} event - The click event.
   * @param {Object} board - The board object.
   * @param {HTMLInputElement} startInput - Start date input.
   * @param {HTMLInputElement} endInput - End date input.
   */
  async function handleReserveClick(event, board, startInput, endInput) {
    try {
      let btn = event.target;

      if (btn.textContent === "Reserve") {
        btn.textContent = "Confirm";
        btn.classList.add("confirm-mode");
      } else if (btn.textContent === "Confirm") {
        if (!startInput.value || !endInput.value) {
          showFeedback(btn, {success: false, message: "Please select dates"});
        } else {
          await makeReservationRequest(btn, board.id, startInput.value, endInput.value);
        }
      }
    } catch (err) {
      handleFetchError(err);
    }
  }

  /**
   * Sends the reservation request to the API.
   * @param {HTMLElement} btn - The button.
   * @param {number} boardId - The board ID.
   * @param {string} startDate - Start date string.
   * @param {string} endDate - End date string.
   */
  async function makeReservationRequest(btn, boardId, startDate, endDate) {
    try {
      let params = new FormData();
      params.append("boardId", boardId);
      params.append("startDate", startDate);
      params.append("endDate", endDate);

      let response = await fetch("/api/boards/reserve", {
        method: "POST",
        headers: {
          "authorization": `Bearer ${sessionStorage.getItem("token")}`
        },
        body: params
      });

      await statusCheck(response);
      let result = await response.json();
      handleReservationResponse(result, btn);
    } catch (error) {
      handleFetchError(error);
    }
  }

  /**
   * Handles the reservation response to show feedback.
   * @param {Object} response - The fetch response.
   * @param {HTMLElement} btn - The confirmation button.
   */
  function handleReservationResponse(response, btn) {
    showFeedback(btn, response);
    const durationSuccess = 15000;
    const durationFailure = 5000;
    let duration = response.success ? durationSuccess : durationFailure;
    setTimeout(() => {
      if (response.success) {
        fetchBoards({});
      }
    }, duration);
  }

  /**
   * Helper function to display temporary feedback on the button.
   * @param {HTMLElement} btn - The button.
   * @param {Object} response - Response object from the API.
   */
  function showFeedback(btn, response) {
    let isSuccess = response.success;
    let feedbackParagraph = document.createElement("p");
    feedbackParagraph.textContent = response.message;
    btn.parentNode.appendChild(feedbackParagraph);
    btn.textContent = isSuccess ? "Reservation Successful" : "Failed";
    btn.disabled = true;
    if (isSuccess) {
      btn.classList.add("success-btn");
    } else {
      btn.classList.add("failure-btn");
    }
    const durationSuccess = 15000;
    const durationFailure = 5000;
    let duration = isSuccess ? durationSuccess : durationFailure;
    setTimeout(() => {
      btn.textContent = "Reserve";
      btn.classList.remove("confirm-mode");
      btn.disabled = false;
      rm(feedbackParagraph);
      btn.classList.remove(isSuccess ? "success-btn" : "failure-btn");
    }, duration);
  }

  /**
   * Closes the pop-up info of a board if the user clicks outside of it.
   * @param {Event} event - the click event.
   */
  function closePopUpInfoOnClickOutside(event) {
    let popUp = qs(".board-additional-info:not(.hidden)");
    if (
      popUp &&
      !popUp.contains(event.target) &&
      !Array.from(qsa(".board-classic-display")).some(el => el.contains(event.target))
    ) {
      popUp.classList.add("hidden");
    }
  }

  // Tools Functions

  /**
   * Handles fetch errors by displaying an error section.
   */
  function handleFetchError() {
    const errorSection = id("error");
    if (errorSection) {
      errorSection.classList.remove("hidden");
    }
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
    element.parentNode.removeChild(element);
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