/*
 * Name: Grégoire Martin-Guerre
 * Date: December 4, 2025
 * Section: CSE 154 AD
 *
 * This is the javascript file that contains functions shared across multiple
 * pages.
 * It sets the user profile image if the user is logged in.
 */
"use strict";
(function() {
  window.addEventListener("load", init);

  /**
   * sets up necessary functionality when page loads
   */
  function init() {
    setUserImage();
  }

  /**
   * Sets the user profile image if the user is logged in
   */
  function setUserImage() {
    let username = sessionStorage.getItem("username");
    if (username) {
      let profilePhoto = id("profile-photo");
      if (profilePhoto) {
        profilePhoto.src = "img/pp/" + username + ".jpg";
      }
    }
  }

  // Tools Functions
  /**
   * Returns the element that has the ID attribute with the specified value.
   * @param {string} id - element ID.
   * @returns {object} - DOM object associated with id.
   */
  function id(id) {
    return document.getElementById(id);
  }
})();