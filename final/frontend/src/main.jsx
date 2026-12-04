import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

// The bare site root opens the 3D landing page; every tab link (/#queue, /#map, ...) still opens the workbench directly.
if (window.location.pathname === "/" && !window.location.hash) {
  window.location.replace("/digital-twin.html");
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
