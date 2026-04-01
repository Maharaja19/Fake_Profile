// server.js
const express = require("express");
const path = require("path");
const app = express();

app.use("/css", express.static(path.join(__dirname, "css")));
app.use("/frontend", express.static(path.join(__dirname, "frontend")));

app.get("/", (req, res) => res.sendFile(path.join(__dirname, "views", "index.html")));
app.get("/signup", (req, res) => res.sendFile(path.join(__dirname, "views", "signup.html")));
app.get("/home", (req, res) => res.sendFile(path.join(__dirname, "views", "home.html")));
app.get("/verifier", (req, res) => res.sendFile(path.join(__dirname, "frontend", "index.html")));

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log("Server running on http://localhost:" + PORT));
