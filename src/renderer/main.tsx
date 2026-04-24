import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import { Hud } from "./Hud";
import "./styles/app.css";

const root = ReactDOM.createRoot(document.getElementById("root")!);

const isHud = window.location.hash === "#/hud" || window.location.href.includes("/#/hud");

if (isHud) {
  root.render(<Hud />);
} else {
  root.render(
    <React.StrictMode>
      <App />
    </React.StrictMode>
  );
}

