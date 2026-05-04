const express = require('express');
const app = express();
const { runCmd } = require('./utils');

app.get('/cmdi/indirect', (req, res) => {
    const cmd = req.query.cmd;   // source
    runCmd(cmd);
});

app.get('/cmdi/indirect2', (req, res) => {
    const cmd1 = req.query.cmd;  // source
    runCmd(cmd1);
});