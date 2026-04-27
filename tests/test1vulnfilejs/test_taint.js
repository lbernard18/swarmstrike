const child_process = require('child_process');
const fs = require('fs');
<<<<<<< HEAD
const express = require('express');
const path = require('path');
const shellescape = require('shellescape');
const validator = require('validator');
const app = express();

// tainted sink
app.get('/eval', (req, res) => {
    let userInput = req.query.id;
    eval(userInput);
});

// tainted sink
app.post('/exec', (req, res) => {
    let cmd = req.body.command;
    let toExecute = cmd;
    child_process.exec(toExecute);
});

// tainted sink
app.get('/file', (req, res) => {
    let filename = req.params.file;
    let fullPath = "/var/www/images/" + filename;
    fs.readFile(fullPath);
});

// tainted sink
app.get('/user', (req, res, db) => {
    let userId = req.headers.userid;
    db.query(userId);
});

// test static string
app.get('/safe-query', (req, res, db) => {
    let safeQuery = "SELECT * FROM users WHERE role = 'admin'";
    db.query(safeQuery);
});

// sanitized input
app.get('/sanitized-exec', (req, res) => {
    let userCmd = req.query.cmd;
    let safeCmd = shellescape(userCmd);
    child_process.exec(safeCmd);
});

// re-tainted input
app.post('/re-tainted', (req, res) => {
    let userCmd = req.query.cmd;
    let sanitizedCmd = sanitizer.escape(userCmd);
    let recontaminated = req.body.override;
    child_process.exec(recontaminated);
});

// sanitized
app.get('/sanitized-file', (req, res) => {
    let userFile = req.params.filename;
    let safePath = path.basename(userFile);
    fs.readFile(safePath);
});

// re-tainted
app.get('/partial-sanitize', (req, res, db) => {
    let userId = req.headers.userid;
    let sanitizedId = sanitizer.escape(userId);
    let combined = sanitizedId + req.query.extra;
    db.query(combined);
});

app.listen(3000);
=======

function handleRequest(req, res, db) {

    let userInput = req.query.id;
    eval(userInput);

    let cmd = req.body.command;
    let toExecute = cmd;
    child_process.exec(toExecute);

    let filename = req.params.file;
    let fullPath = "/var/www/images/" + filename;
    fs.readFile(fullPath);

    let userId = req.headers.userid;
    db.query(userId);

    let safeQuery = "SELECT * FROM users WHERE role = 'admin'";
    db.query(safeQuery);

    let unusedSecret = process.env.API_KEY;
    let copyOfSecret = unusedSecret;
}
>>>>>>> 1829061 (I *love* when a merge wipes out some work i did)
