/*
 * Name: Niannian Yang & Grégoire Martin-Guerre
 * Date: December 04, 2025
 * Section: CSE 154 AB & AD
 *
 * This is the JS to implement the UI for the create account page (create-an-account.html).
 * It handles user registration, including form submission,
 * profile picture generation, and redirection upon successful account creation.
 */
"use strict";

(function() {
  window.addEventListener("load", init);

  const REGISTER_URL = "/api/register";

  /**
   * Sets up necessary functionality when page loads
   */
  function init() {
    id("createform").addEventListener("submit", handleSignup);
  }

  /**
   * Handles signup form submission
   * @param {Event} event - The submit event
   */
  async function handleSignup(event) {
    event.preventDefault();
    let email = id("email").value;
    let username = id("username").value;
    let password = id("password").value;
    let params = new FormData();
    params.append("email", email);
    params.append("username", username);
    params.append("password", password);
    try {
      let response = await fetch(REGISTER_URL, {method: "POST", body: params});
      await statusCheck(response);
      let data = await response.json();
      processSignupResponse(data);
    } catch (err) {
      handleError(err, false);
    }
  }

  /**
   * Processes the signup response from the server
   * @param {object} data - The signup response data
   */
  function processSignupResponse(data) {
    sessionStorage.setItem("userId", data.user.username);
    sessionStorage.setItem("token", data.token);
    showSuccessMessage();
    generateRandomProfileImage(data.user.username);
    const timeoutDuration = 1500;
    setTimeout(() => {
      window.location.href = "index.html";
    }, timeoutDuration);
  }

  /**
   * Displays a success message to the user
   */
  function showSuccessMessage() {
    let form = id("createform");
    let existingMsg = qs(".success-message");
    if (existingMsg) {
      existingMsg.remove();
    }
    let successMsg = document.createElement("p");
    successMsg.classList.add("success-message");
    successMsg.textContent = "Account created successfully! Redirecting...";
    form.appendChild(successMsg);
  }

  /**
   * Generates a random profile image and uploads it to the server
   * @param {string} usernameParam - The username of the new account
   * @returns {Promise<void>} - A promise that resolves when the upload is complete
   */
  async function generateRandomProfileImage(usernameParam) {
    let file = generateProfilePictureFile(usernameParam);
    let token = sessionStorage.getItem("token");
    if (!token) {
      window.location.href = "login.html";
    } else {
      await uploadProfilePicture(file, token);
    }
  }

  /**
   * Uploads a profile picture to the server.
   * @param {File} file - The profile picture file to upload.
   * @param {string} token - The authentication token.
   * @returns {Promise<void>} - A promise that resolves when upload is complete.
   */
  async function uploadProfilePicture(file, token) {
    let formData = new FormData();
    formData.append("profilePicture", file);

    try {
      let response = await fetch("/api/upload-profile-picture", {
        method: "POST",
        headers: {
          "Authorization": "Bearer " + token
        },
        body: formData
      });
      await statusCheck(response);
    } catch (err) {
      handleError(err, true);
    }
  }

  /**
   * Generates a profile picture with the first letter of a username on a solid background.
   * @param {string} usernameParam The name to extract the first letter from.
   * @param {string} canvasSize The desired size (width and height) in pixels.
   * @param {string} backgroundColor The CSS color for the background.
   * @param {string} foregroundColor The CSS color for the letter.
   * @param {string} font The font style/family.
   * @returns {string} A data URL for the generated JPG image.
   */
  function generateProfilePicture(
    usernameParam,
    canvasSize = "150",
    backgroundColor = "rgb(107, 105, 203)",
    foregroundColor = "rgb(195, 231, 246)",
    font = "bold 65px Arial"
  ) {
    const size = parseInt(canvasSize);

    const initial = usernameParam.trim()
      .charAt(0)
      .toUpperCase();

    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");

    canvas.width = size;
    canvas.height = size;

    ctx.fillStyle = backgroundColor;
    const xyCenter = 0;
    ctx.fillRect(xyCenter, xyCenter, size, size);

    ctx.fillStyle = foregroundColor;
    ctx.font = font;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    const denominatorForHalfSize = 2;
    const centerX = size / denominatorForHalfSize;
    const centerY = size / denominatorForHalfSize;

    ctx.fillText(initial, centerX, centerY);

    const imageQuality = 0.9;
    return canvas.toDataURL('image/jpeg', imageQuality);
  }

  /**
   * Converts a Data URL (base64 string) into a Blob object.
   * @param {string} dataUrl The data URL string (e.g., 'data:image/jpeg;base64,...').
   * @returns {Blob} The Blob object containing the image data.
   */
  function dataURLtoBlob(dataUrl) {
    const parts = dataUrl.split(',');
    const mime = parts[0].match(/:(.*?);/)[1];
    const b64Data = parts[1];

    const byteString = atob(b64Data);

    const ab = new ArrayBuffer(byteString.length);
    const ia = new Uint8Array(ab);

    for (let i = 0; i < byteString.length; i++) {
      ia[i] = byteString.charCodeAt(i);
    }

    return new Blob([ab], {type: mime});
  }

  /**
   * Generates the profile picture and returns it as a File object.
   * @param {string} usernameParam The name to extract the first letter from.
   * @returns {File} The generated profile picture as a File object.
   */
  function generateProfilePictureFile(usernameParam) {
    const profilePicDataUrl = generateProfilePicture(usernameParam);

    const imageBlob = dataURLtoBlob(profilePicDataUrl);

    const filename = usernameParam + ".jpg";

    const profileFile = new File([imageBlob], filename, {
      type: 'image/jpg',
      lastModified: new Date().getTime()
    });

    return profileFile;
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
   * @param {Error} err - The error object
   * @param {boolean} isImageProblem - Whether the error is related to image upload
   */
  function handleError(err, isImageProblem) {
    if (err) {
      let form = id("createform");
      let existingError = qs(".error-message");
      if (existingError) {
        existingError.remove();
      }
      let errorMsg = document.createElement("p");
      errorMsg.classList.add("error-message");
      if (isImageProblem) {
        errorMsg.textContent = "Profile picture generation failed. Please try again.";
      } else {
        errorMsg.textContent = "Registration failed. Username or email may already exist.";
      }
      form.appendChild(errorMsg);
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
