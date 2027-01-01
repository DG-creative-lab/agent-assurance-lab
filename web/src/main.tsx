import { createRoot } from "react-dom/client";
import Hosted from "./app/Hosted";
import App from "./app/App";
const root = document.getElementById("root");
if (!root) throw new Error("Missing workspace root");
createRoot(root).render(location.pathname === "/" ? <App /> : <Hosted />);
