import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "./index.css";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <p className="p-6 font-display text-4xl font-bold">Seatwise</p>
  </StrictMode>,
);
