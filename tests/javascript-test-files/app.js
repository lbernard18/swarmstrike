/*
 * Name: Grégoire Martin-Guerre
 * Date: November 25, 2025
 * Section: CSE 154 AD
 *
 * This file contains the server-side code for the Husky Surf Club page.
 * It defines all the API endpoints and their logic, handling requests related to
 * events, ride-sharing, board rentals, user authentication, and club information.
 * For more informations, refer to APIDOC.md file.
 */

'use strict';

// Module imports
const express = require('express');
const app = express();

const multer = require("multer");

const sqlite3 = require('sqlite3');
const sqlite = require('sqlite');

const path = require('path');

const bcrypt = require('bcrypt');

const saltRounds = 10;

const storage = multer.diskStorage({
  /**
   * Defines the destination directory for the uploaded file.
   * @param {object} req - The Express request object.
   * @param {object} file - The file object being uploaded.
   * @param {function} cb - The callback function.
   * @return {void}
   */
  destination: function(req, file, cb) {
    cb(null, 'public/img/pp/');
  },

  /**
   * Defines the filename for the uploaded file.
   * @param {object} req - The Express request object.
   * @param {object} file - The file object being uploaded.
   * @param {function} cb - The callback function.
   * @return {void}
   */
  filename: function(req, file, cb) {
    const user = getUserFromToken(req);
    const fixedFilename = user + '.jpg';
    cb(null, fixedFilename);
  }
});

/**
 * Middleware for handling profile picture uploads using multer.
 * @type {object}
 */
const uploadProfilePic = multer({
  storage: storage,

  /**
   * Filters files based on mimetype and extension.
   * @param {object} req - The Express request object.
   * @param {object} file - The file object being uploaded.
   * @param {function} cb - The callback function.
   * @return {void}
   */
  fileFilter: function(req, file, cb) {
    const allowedTypes = /jpeg|jpg/;
    const extname = allowedTypes.test(path.extname(file.originalname).toLowerCase());
    const mimetype = allowedTypes.test(file.mimetype);
    if (extname && mimetype) {
      return cb(null, true);
    }
    cb(new Error('Only image files are allowed!'));
  }
});

app.use(express.urlencoded({extended: true}));
app.use(express.json());

const INVALID_PARAM_ERROR = 400;
const INVALID_PARAM_ERROR_MSG = "Missing one or more of the required params.";
const SERVER_ERROR = 500;
const SERVER_ERROR_MSG = "An error occured on the server. Try again later.";
const NOT_FOUND_ERROR = 404;
const USER_NOT_FOUND_ERROR_MSG = "Oops. User not found.";
const AUTH_ERROR = 401;
const AUTH_ERROR_MSG = "Authentication required to access this resource";
const UNAUTHORIZED_ERROR = 401;
const NOT_FOUND_ERROR_MSG = "Resource not found.";
const DB_FILE = "surfclub.db";

/**
 * Retrieves the username from the authorization token.
 * Process found at : https://www.speakeasy.com/openapi/security/security-schemes/security-http
 * It uses a Bearer token which is a base64-encoded string representing the username.
 * @param {object} req - The request object.
 * @returns {string|null} The username or null if invalid.
 */
function getUserFromToken(req) {
  const authHeader = req.headers.authorization;
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return null;
  }
  const token = authHeader.split(' ')[1];
  try {
    let user = Buffer.from(token, 'base64').toString('ascii');
    return user;
  } catch (err) {
    throw err;
  }
}

/**
 * Establishes a database connection to the database and returns the database object.
 * Any errors that occur should be caught in the function that calls this one.
 * @returns {sqlite3.Database} - The database object for the connection.
 */
async function getDBConnection() {
  const db = await sqlite.open({
    filename: DB_FILE,
    driver: sqlite3.Database
  });
  return db;
}

// Endpoint to upload profile picture (must be before multer().none())
app.post(
  "/api/upload-profile-picture",
  uploadProfilePic.single('profilePicture'),
  (req, res) => {

    try {
      const user = getUserFromToken(req);
      if (!user) {
        res.status(UNAUTHORIZED_ERROR)
          .type("text")
          .send(AUTH_ERROR_MSG);
      } else if (!req.file) {
        res.status(INVALID_PARAM_ERROR)
          .type("text")
          .send("No file uploaded.");
      } else {
        const filePath = "img/pp/" + req.file.filename;

        res.type("json")
          .json({
            success: true,
            message: "Profile picture uploaded successfully",
            profilePicture: filePath
          });
      }
    } catch (error) {
      res.status(SERVER_ERROR)
        .type("text")
        .send(SERVER_ERROR_MSG);
    }
  }
);

app.use(multer().none());

// Endpoint for user registration
app.post("/api/register", async (req, res) => {
  try {
    const {username, password, email} = req.body;
    if (!username || !password || !email) {
      res.status(INVALID_PARAM_ERROR)
        .type("text")
        .send(INVALID_PARAM_ERROR_MSG);
    } else {
      const userData = await createNewUser(username, password, email);
      res.type("json")
        .json({
          success: true,
          message: "Account created",
          user: userData.user,
          token: userData.token
        });
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to get upcoming events with ride information
app.get("/api/events", async (req, res) => {
  try {
    const db = await getDBConnection();
    let query = "SELECT id, eventName, type, date, time, location FROM events";
    let params = [];

    if (req.query.type) {
      query += " WHERE type = ?";
      params.push(req.query.type);
    }
    query += " ORDER BY date ASC";

    let events = await db.all(query, params);
    events = await populateEventsDetails(db, events);

    await db.close();
    res.type("json")
      .json({events: events});
  } catch (error) {
    res.type("text")
      .status(SERVER_ERROR)
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to request a spot in a car
app.post("/api/rideshare/request", async (req, res) => {
  try {
    const {eventId, eventName, passenger, carOwner, spotNumber} = req.body;
    if (!eventId || !eventName || !passenger || !carOwner || !spotNumber) {
      res.status(INVALID_PARAM_ERROR)
        .type("text")
        .send("Missing required fields");
    } else {
      const result = await processRideRequest(req.body);
      if (result.error) {
        res.status(result.statusCode)
          .type("text")
          .send(result.message);
      } else {
        res.type("json")
          .json({
            success: true,
            message: `Ride request sent successfully to ${carOwner}`,
            requestDetails: result.requestDetails
          });
      }
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to cancel a ride request and free the spot
app.post("/api/rideshare/cancel", async (req, res) => {
  try {
    const {requestId} = req.body;
    if (!requestId) {
      res.status(INVALID_PARAM_ERROR)
        .type("text")
        .send(INVALID_PARAM_ERROR_MSG);
    } else {
      const result = await cancelRideRequest(requestId);
      if (result.error) {
        res.status(result.statusCode)
          .type("text")
          .send(result.message);
      } else {
        res.type("json")
          .json({success: true, message: "Ride request cancelled successfully"});
      }
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to get available boards
app.get("/api/boards", async (req, res) => {
  try {
    const db = await getDBConnection();
    const {sqlQuery: query, params} = getQueryGetBoards(req.query);
    let boards = await db.all(query, params);
    await db.close();
    res.type("json")
      .json({boards: boards});
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to get board details
app.get("/api/boards/:id", async (req, res) => {
  try {
    const db = await getDBConnection();
    const board = await db.get("SELECT * FROM boards WHERE id = ?", [req.params.id]);
    if (!board) {
      await db.close();
      res.status(NOT_FOUND_ERROR)
        .type("text")
        .send("Board not found");
    } else {

      const query = "SELECT codeID, user, startDate, endDate FROM reservations WHERE boardId = ?";
      const reservations = await db.all(query, [req.params.id]);
      await db.close();

      board.upcomingReservations = reservations;
      res.type("json")
        .json(board);
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to reserve a board
app.post("/api/boards/reserve", async (req, res) => {
  try {
    const user = getUserFromToken(req);
    if (!user) {
      res.status(UNAUTHORIZED_ERROR)
        .type("text")
        .send(AUTH_ERROR_MSG);
    } else {
      const {boardId, startDate, endDate} = req.body;
      if (!boardId || !startDate || !endDate) {
        res.status(INVALID_PARAM_ERROR)
          .type("text")
          .send(INVALID_PARAM_ERROR_MSG);
      } else {
        const result = await processBoardReservation(user, boardId, startDate, endDate, req.body);
        res.type("json")
          .json(result);
      }
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to get homepage items
app.get("/api/homepage-items", async (req, res) => {
  try {
    const db = await getDBConnection();
    const eventsQuery = "SELECT id, eventName, date, time, location, type FROM events " +
      "ORDER BY date ASC LIMIT 5";
    const events = await db.all(eventsQuery);
    const annoucementsQuery = "SELECT id, title, date, content, priority FROM annoucements " +
      "ORDER BY date DESC LIMIT 5";
    const announcements = await db.all(annoucementsQuery);
    await db.close();
    res.type("json")
      .json({upcomingEvents: events, announcements: announcements});
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint for user login
app.post("/api/login", async (req, res) => {
  try {
    const {username, password} = req.body;
    if (!username || !password) {
      res.status(INVALID_PARAM_ERROR)
        .type("text")
        .send(INVALID_PARAM_ERROR_MSG);
    } else {
      const result = await authenticateUser(username, password);
      if (result.error) {
        res.status(UNAUTHORIZED_ERROR)
          .type("text")
          .send(AUTH_ERROR_MSG);
      } else {
        res.type("json")
          .json({user: result.user, token: result.token});
      }
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to get user info
app.get("/api/user-info", async (req, res) => {
  try {
    const username = getUserFromToken(req);
    if (!username) {
      res.status(AUTH_ERROR)
        .type("text")
        .send(AUTH_ERROR_MSG);
    } else {

      const db = await getDBConnection();
      const user = await db.get("SELECT * FROM users WHERE username = ?", [username]);
      await db.close();

      if (user) {
        res.json(user);
      } else {
        res.status(NOT_FOUND_ERROR)
          .type("text")
          .send(USER_NOT_FOUND_ERROR_MSG);
      }
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Endpoint to get user reservations
app.get("/api/user-reservations", async (req, res) => {
  try {
    const username = getUserFromToken(req);
    if (!username) {
      res.status(AUTH_ERROR)
        .type("text")
        .send(AUTH_ERROR_MSG);
    } else {

      const db = await getDBConnection();
      const reservations = await db.all("SELECT * FROM reservations WHERE user = ?", [username]);
      const rides = await db.all("SELECT * FROM requestsSpots WHERE passenger = ?", [username]);
      await db.close();

      res.type("json")
        .json({reservations, rideShareRequests: rides});
    }
  } catch (error) {
    res.status(SERVER_ERROR)
      .type("text")
      .send(SERVER_ERROR_MSG);
  }
});

// Helper functions

/**
 * Hashes a password using bcrypt.
 * @param {string} password - The password to hash
 * @returns {Promise<string>} The hashed password
 */
async function hashPassword(password) {
  try {
    let passWordHashed = await bcrypt.hash(password, saltRounds);
    return passWordHashed;
  } catch (err) {
    throw err;
  }
}

/**
 * Verifies a password against a hash using bcrypt.
 * @param {string} password - The password to verify
 * @param {string} hashStored - The hash to compare against
 * @returns {Promise<boolean>} True if the password matches the hash, false otherwise
 */
async function verifyPassword(password, hashStored) {
  try {
    const match = await bcrypt.compare(password, hashStored);
    return match;
  } catch (err) {
    throw err;
  }
}

/**
 * Constructs the SQL query and parameters for fetching boards based on the provided filters.
 * @param {Object} query - The query parameters for filters -> type, volume, startDate, endDate.
 * @returns {Object} The constructed SQL query and parameters.
 */
function getQueryGetBoards(query) {
  let baseQuery = "SELECT id, type, condition, brand, size, volume, description," +
    " available FROM boards";
  let conditions = [];
  let params = [];

  if (query.type) {
    conditions.push("type = ?");
    params.push(query.type);
  }

  let volumeCondition = getQueryAddingForVolumeFilter(query);
  if (volumeCondition !== "") {
    conditions.push(volumeCondition);
  }

  if (query.startDate && query.endDate) {
    conditions.push(
      "id NOT IN (" +
      "SELECT boardId FROM reservations WHERE endDate >= ? AND startDate <= ?" +
      ")"
    );
    params.push(query.startDate);
    params.push(query.endDate);
  }

  let sqlQuery = baseQuery;
  if (conditions.length > 0) {
    sqlQuery += " WHERE " + conditions.join(" AND ");
  }
  return {sqlQuery, params};
}

/**
 * Generates the SQL condition for volume filtering based on the query parameter.
 * @param {Object} query - The query parameters containing the volume filter.
 * @returns {string} The SQL condition for volume filtering.
 */
function getQueryAddingForVolumeFilter(query) {
  let volumeCondition = "";
  if (query.volume) {
    if (query.volume === "small") {
      volumeCondition = "volume < 40";
    } else if (query.volume === "medium") {
      volumeCondition = "volume >= 40 AND volume <= 60";
    } else if (query.volume === "large") {
      volumeCondition = "volume > 60";
    }
  }
  return volumeCondition;
}

/**
 * Checks if a board is available for reservation between the given dates.
 * @param {int} boardId - The ID of the board to check.
 * @param {string} startDate - The start date of the reservation.
 * @param {string} endDate - The end date of the reservation.
 * @returns {boolean} True if the board is available, false otherwise.
 */
async function checkBoardAvailability(boardId, startDate, endDate) {
  let db = await getDBConnection();
  const availabilityQuery = "SELECT boardId FROM reservations WHERE boardId = ? AND " +
    "(endDate >= ?) AND (startDate <= ?)";
  let overlappingReservations = await db.all(availabilityQuery, [boardId, startDate, endDate]);
  await db.close();
  return overlappingReservations.length === 0;
}

/**
 * Checks if a user has enough reservation days left based on their role limit.
 * @param {int} limit - The maximum number of reservation days allowed for the user's role.
 * @param {Object} daysOfReservationInMonth - An object mapping "YYYY-MM" to number of days.
 * @param {string} user - The username of the user.
 * @returns {boolean} True if the user has enough days left, false otherwise.
 */
async function doesUserHaveEnoughDaysLeft(limit, daysOfReservationInMonth, user) {
  let limitExceeded = false;
  const db = await getDBConnection();
  for (let monthYear in daysOfReservationInMonth) {
    let newDays = daysOfReservationInMonth[monthYear];
    const reservedDaysQuery = `
      SELECT startDate, endDate
      FROM reservations
      WHERE user = ? AND
      (strftime('%Y-%m', startDate) = ?
      OR strftime('%Y-%m', endDate) = ?
      OR (? BETWEEN startDate AND endDate))
    `;
    const existingReservations = await db.all(
      reservedDaysQuery,
      [user, monthYear, monthYear, monthYear + '-15']
    );

    let totalReservedDays = 0;
    existingReservations.forEach(res => {
      const existingDaysInMonth = getDatesBetween(new Date(res.startDate), new Date(res.endDate));
      totalReservedDays += existingDaysInMonth[monthYear] || 0;
    });

    if (totalReservedDays + newDays > limit) {
      limitExceeded = true;
    }
  }
  await db.close();

  return !limitExceeded;
}

/**
 * Retrieves the role of a user from the database.
 * @param {string} user - The username of the user.
 * @returns {string} The role of the user.
 */
async function getUserRole(user) {
  try {
    const db = await getDBConnection();

    const userInfo = await db.get("SELECT role FROM users WHERE username = ?", [user]);
    if (!userInfo) {
      await db.close();
      throw new Error(USER_NOT_FOUND_ERROR_MSG);
    }
    await db.close();
    return userInfo.role;
  } catch (error) {
    throw error;
  }
}

/**
 * Generates an object mapping "YYYY-MM" to number of days in that month
 * between the start and end dates (inclusive).
 * @param {Date} start -The start date.
 * @param {Date} end - The end date.
 * @returns {Object} An object mapping "YYYY-MM" to number of days in that month.
 */
function getDatesBetween(start, end) {
  const result = {};
  let currentDate = new Date(start.getTime());

  const endDateInclusive = new Date(end.getTime());
  endDateInclusive.setDate(endDateInclusive.getDate() + 1);

  while (currentDate < endDateInclusive) {
    const year = currentDate.getFullYear();
    const month = String(currentDate.getMonth() + 1).padStart(2, '0');
    const monthYear = `${year}-${month}`;

    result[monthYear] = (result[monthYear] || 0) + 1;

    let previousDate = new Date(currentDate.getTime());
    currentDate = new Date(currentDate.getTime());
    currentDate.setDate(previousDate.getDate() + 1);
  }
  return result;
}

/**
 * Generates a random, unique confirmation code for a board reservation.
 * Format: SURF-XXXX-YYYY where X and Y are alphanumeric.
 * It retries generation until a unique code is found in the reservations table.
 * @param {sqlite3.Database} db - The SQLite database connection object.
 * @returns {string} The unique reservation code ID.
 */
async function generateUniqueReservationCode(db) {
  const characters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  const CODE_LENGTH = 8;
  let codeID;
  let isUnique = false;

  while (!isUnique) {
    let randomPart = '';
    for (let i = 0; i < CODE_LENGTH; i++) {
      randomPart += characters.charAt(Math.floor(Math.random() * characters.length));
    }
    const numberOfDigitsInGroup = 4;
    codeID = `SURF-${randomPart.slice(0, numberOfDigitsInGroup)}` +
      `-${randomPart.slice(numberOfDigitsInGroup)}`;

    const existing = await db.get("SELECT 1 FROM reservations WHERE codeID = ?", [codeID]);
    if (!existing) {
      isUnique = true;
    }
  }
  return codeID;
}

/**
 * Populates event details with additional information from the database.
 * Specifically, for surf events, it adds surf spot information.
 * It also retrieves associated cars and their spots for each event.
 * @param {sqlite3.Database} db - The database connection.
 * @param {Event[]} events - The list of events to populate details for.
 * @returns {Event[]} - The list of events with populated details.
 */
async function populateEventsDetails(db, events) {
  for (let event of events) {
    if (event.type === 'surfday') {
      const query = "SELECT * FROM surfSpots WHERE location = ?";
      event.spotInfo = await db.get(query, [event.location]);
    }
    const carsQuery = "SELECT id, owner, capacity, eventId FROM cars WHERE eventId = ?";
    const cars = await db.all(carsQuery, [event.id]);
    for (let car of cars) {
      const numberOfDigits = 4;
      const idPattern = String(car.id).padStart(numberOfDigits, '0') + '-%';
      const spotsQuery = "SELECT id, passenger, status FROM carSpots" +
        " WHERE id LIKE ? ORDER BY id ASC";
      const spots = await db.all(spotsQuery, [idPattern]);
      car.carSpots = spots.map(spot => ({...spot, status: spot.status || 'available'}));
    }
    event.cars = cars;
  }
  return events;
}

/**
 * Formats car spot ID as "0001-01" where "0001" is the car ID and "01" is the spot number.
 * 4 digits for car ID and 2 digits for spot number, padded with leading zeros.
 * @param {number} carId - The ID of the car.
 * @param {number} spotNum - The spot number.
 * @returns {string} - The formatted car spot ID.
 */
function formatCarSpotId(carId, spotNum) {
  const numberOfDigitsCar = 4;
  const numberOfDigitsSpot = 2;
  const formattedCarId = String(carId).padStart(numberOfDigitsCar, '0');
  const formattedSpotNum = String(spotNum).padStart(numberOfDigitsSpot, '0');
  return `${formattedCarId}-${formattedSpotNum}`;
}

/**
 * Creates a ride request in the database and updates the car spot status to 'pending'.
 * @param {Database} db - The database connection.
 * @param {object} body - The request body containing event and car details.
 * @param {string} spotId - The ID of the car spot.
 */
async function createRideRequest(db, body, spotId) {
  const insertQuery = "INSERT INTO requestsSpots" +
    " (id, eventId, eventName, passenger, carOwner, spotNumber, status)" +
    " VALUES (?, ?, ?, ?, ?, ?, ?)";
  await db.run(
    insertQuery,
    [
      spotId,
      body.eventId,
      body.eventName,
      body.passenger,
      body.carOwner,
      body.spotNumber,
      "pending"
    ]
  );
  const updateQuery = "UPDATE carSpots SET passenger = ?, status = 'pending' WHERE id = ?";
  await db.run(updateQuery, [body.passenger, spotId]);
}

/**
 * Creates a new user in the database.
 * @param {string} username - The username for the new user.
 * @param {string} password - The password for the new user.
 * @param {string} email - The email for the new user.
 * @returns {Promise<object>} User data and token object.
 */
async function createNewUser(username, password, email) {
  const db = await getDBConnection();
  const role = "casualMember";
  const creationDate = new Date().toISOString()
    .split('T')[0];
  let hashedPassword = await hashPassword(password);

  const insertQuery = "INSERT INTO users " +
    "(username, password, email, creationDate, role) " +
    "VALUES (?, ?, ?, ?, ?)";

  await db.run(
    insertQuery,
    [username, hashedPassword, email, creationDate, role]
  );
  await db.close();

  return {
    user: {username, email, role, creationDate},
    token: Buffer.from(username).toString('base64')
  };
}

/**
 * Processes a ride request and validates the car and spot availability.
 * @param {object} requestBody - The ride request body with eventId, eventName,
 * passenger, carOwner, spotNumber.
 * @returns {Promise<object>} Result object with error status or request details.
 */
async function processRideRequest(requestBody) {
  const {eventId, carOwner, spotNumber} = requestBody;
  const validationResult = await validateRideRequest(requestBody);
  if (validationResult.error) {
    return validationResult;
  }
  await createRideRequest(validationResult.db, requestBody, validationResult.spotId);
  await validationResult.db.close();
  return {
    error: false,
    requestDetails: {eventId, carOwner, spotNumber, status: "pending"}
  };
}

/**
 * Validates a ride request including car and spot availability.
 * @param {object} requestBody - The ride request body.
 * @returns {Promise<object>} Validation result with error status or db and spotId.
 */
async function validateRideRequest(requestBody) {
  const {carOwner, eventId, spotNumber} = requestBody;
  const db = await getDBConnection();
  const carsQuery = "SELECT id FROM cars WHERE owner = ? AND eventId = ?";
  const car = await db.get(carsQuery, [carOwner, eventId]);
  if (!car) {
    await db.close();
    return {error: true, statusCode: NOT_FOUND_ERROR, message: "Car not found"};
  }

  const spotId = formatCarSpotId(car.id, spotNumber);
  const spotQuery = "SELECT status FROM carSpots WHERE id = ?";
  const spot = await db.get(spotQuery, [spotId]);
  if (!spot) {
    await db.close();
    return {error: true, statusCode: NOT_FOUND_ERROR, message: "Spot does not exist"};
  }
  if (spot.status && spot.status !== 'available') {
    await db.close();
    return {
      error: true,
      statusCode: INVALID_PARAM_ERROR,
      message: "Spot is already occupied or pending"
    };
  }
  return {error: false, db: db, spotId: spotId};
}

/**
 * Cancels a ride request and frees the associated car spot.
 * @param {string} requestId - The ID of the ride request to cancel.
 * @returns {Promise<object>} Result object with error status or success flag.
 */
async function cancelRideRequest(requestId) {
  const db = await getDBConnection();
  const request = await db.get("SELECT * FROM requestsSpots WHERE id = ?", [requestId]);

  if (!request) {
    await db.close();
    return {error: true, statusCode: NOT_FOUND_ERROR, message: NOT_FOUND_ERROR_MSG};
  }
  const carsQuery = "SELECT id FROM cars WHERE owner = ? AND eventId = ?";
  const car = await db.get(carsQuery, [request.carOwner, request.eventId]);
  if (car) {
    const spotId = formatCarSpotId(car.id, request.spotNumber);
    await db.run("UPDATE carSpots SET passenger = NULL, status = 'available'" +
      " WHERE id = ?", [spotId]);
  }
  await db.run("DELETE FROM requestsSpots WHERE id = ?", [requestId]);
  await db.close();
  return {error: false};
}

/**
 * Processes a board reservation including validation and database insertion.
 * @param {string} user - The username making the reservation.
 * @param {number} boardId - The ID of the board to reserve.
 * @param {string} startDate - The start date of the reservation.
 * @param {string} endDate - The end date of the reservation.
 * @param {object} requestBody - The original request body.
 * @returns {Promise<object>} Result object with success status and message or error details.
 */
async function processBoardReservation(user, boardId, startDate, endDate, requestBody) {
  const validationResult = await validateReservation(user, boardId, startDate, endDate);
  if (!validationResult.valid) {
    return validationResult;
  }
  return createReservation(user, boardId, startDate, endDate, requestBody);
}

/**
 * Validates a board reservation request.
 * @param {string} user - The username making the reservation.
 * @param {number} boardId - The ID of the board to reserve.
 * @param {string} startDate - The start date of the reservation.
 * @param {string} endDate - The end date of the reservation.
 * @returns {Promise<object>} Validation result object.
 */
async function validateReservation(user, boardId, startDate, endDate) {
  const userLimits = {
    "roles": {
      "chair": 10,
      "activeMember": 5,
      "casualMember": 2
    }
  };
  let role = await getUserRole(user);
  let limits = userLimits.roles[role];
  const daysOfReservation = getDatesBetween(new Date(startDate), new Date(endDate));
  let hasEnoughDays = await doesUserHaveEnoughDaysLeft(limits, daysOfReservation, user);

  if (!hasEnoughDays) {
    return {
      valid: false,
      success: false,
      message: "Reservation limit exceeded for your role"
    };
  }
  let isBoardAvailable = await checkBoardAvailability(boardId, startDate, endDate);
  if (!isBoardAvailable) {
    return {
      valid: false,
      success: false,
      message: "Board not available for the selected dates"
    };
  }
  return {valid: true};
}

/**
 * Creates a board reservation in the database.
 * @param {string} user - The username making the reservation.
 * @param {number} boardId - The ID of the board to reserve.
 * @param {string} startDate - The start date of the reservation.
 * @param {string} endDate - The end date of the reservation.
 * @param {object} requestBody - The original request body.
 * @returns {Promise<object>} Reservation result object.
 */
async function createReservation(user, boardId, startDate, endDate, requestBody) {
  const db = await getDBConnection();
  const codeID = await generateUniqueReservationCode(db);
  const insertQuery = "INSERT INTO reservations" +
    " (codeID, boardId, startDate, endDate, user) " +
    "VALUES (?, ?, ?, ?, ?)";
  await db.run(
    insertQuery,
    [codeID, boardId, startDate, endDate, user]
  );
  await db.close();
  return {
    success: true,
    message: "Board reserved : Confirmation code " + codeID,
    reservationDetails: {codeID, ...requestBody, user}
  };
}

/**
 * Authenticates a user with username and password.
 * @param {string} username - The username to authenticate.
 * @param {string} password - The password to verify.
 * @returns {Promise<object>} Result object with error flag, or user data and token.
 */
async function authenticateUser(username, password) {
  const db = await getDBConnection();
  const queryUser = "SELECT username, password, email, role FROM users WHERE username = ?";
  const userRecord = await db.get(queryUser, [username]);

  if (!userRecord) {
    await db.close();
    return {error: true};
  }
  const hashedPassword = userRecord.password;
  const passwordMatch = await verifyPassword(password, hashedPassword);
  await db.close();

  if (passwordMatch) {
    const sessionToken = Buffer.from(username).toString('base64');
    return {error: false, user: userRecord, token: sessionToken};
  }
  return {error: true};
}

// Serve static files from the "public" directory
app.use(express.static('public'));

// Start the server
const PORT_NUMBER = 8000;
const PORT = process.env.PORT || PORT_NUMBER;
app.listen(PORT);