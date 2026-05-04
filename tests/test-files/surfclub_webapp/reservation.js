/*
 * Name: Grégoire Martin-Guerre
 * Date: November 2, 2025
 * Section: CSE 154 AD
 *
 * This is the JS to implement the UI for the reservation page (reservation.html).
 * It manages the filter pop-up for reservations.
 */
"use strict";
(function() {
  window.addEventListener("load", init);

  /**
   * sets up necessary functionality when page loads
   */
  function init() {
    id("filter-btn").addEventListener("click", toggleFilterPopUp);
    qsa(".exit-btn").forEach(element => {
      element.addEventListener("click", clearErrorSection);
    });
    window.addEventListener("click", closePopUpOnClickOutside);
  }

  /**
   * Toggles the visibility of the filter pop-up and positions it correctly
   */
  function toggleFilterPopUp() {
    let popUp = id("filtering-pop-up");
    let btn = id("filter-btn");
    let rect = btn.getBoundingClientRect();
    let top = 0;
    let left = 0;
    if (window.location.pathname.includes("ride-share.html")) {
      const WIDTH_ADDING_RIDE = 5;
      top = rect.top + window.scrollY;
      left = rect.right + window.scrollX + WIDTH_ADDING_RIDE;
    } else if (window.location.pathname.includes("board-reservation.html")) {
      const HEIGHT_ADDING_BOARD = 5;
      top = rect.bottom + window.scrollY + HEIGHT_ADDING_BOARD;
      left = rect.left + window.scrollX;
    }
    popUp.style.top = (top) + "px";
    popUp.style.left = (left) + "px";
    popUp.classList.toggle("hidden");
  }

  /**
   * Closes the filter pop-up if the user clicks outside of it
   * @param {Event} event - the click event
   */
  function closePopUpOnClickOutside(event) {
    let popUp = id("filtering-pop-up");
    if (!popUp.contains(event.target) && !id("filter-btn").contains(event.target)) {
      popUp.classList.add("hidden");
    }
  }

  // Tools Functions

  /**
   * Clears the error section by hiding it
   */
  function clearErrorSection() {
    id("error").classList.add("hidden");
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
   * Returns the array of elements that match the given CSS selector.
   * @param {string} query - CSS query selector
   * @returns {object[]} array of DOM objects matching the query.
   */
  function qsa(query) {
    return document.querySelectorAll(query);
  }
})();