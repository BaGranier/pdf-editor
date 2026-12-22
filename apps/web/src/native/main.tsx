import { createRoot } from "react-dom/client";
import { App } from "../App";
import { DesktopBootstrapErrorBoundary } from "../components/DesktopBootstrapErrorBoundary";
import { connect } from "./client";

const root = createRoot(document.getElementById("root")!);
void connect().then(() => {
  root.render(<DesktopBootstrapErrorBoundary><App backendUrl="" /></DesktopBootstrapErrorBoundary>);
}).catch(() => root.render(<p role="alert">Moteur natif indisponible.</p>));
