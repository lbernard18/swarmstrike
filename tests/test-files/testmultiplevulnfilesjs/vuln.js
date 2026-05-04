const { exec } = require('child_process');

function runCmd(cmd) {
    exec(cmd);           // sink: cmdi
}

module.exports = { runCmd };