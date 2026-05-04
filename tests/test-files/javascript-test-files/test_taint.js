const child_process = require('child_process');
const fs = require('fs');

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