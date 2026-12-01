import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { getVersion } from "@tauri-apps/api/app";
import { isDesktopRuntime } from "../api/backend";
import { SettingsGuide } from "./SettingsGuide";

vi.mock("@tauri-apps/api/app", () => ({ getVersion: vi.fn() }));
vi.mock("../api/backend", () => ({ isDesktopRuntime: vi.fn() }));

describe("SettingsGuide", () => {
  it("uses the bundled version in the browser and exposes the guide offline", () => {
    vi.mocked(isDesktopRuntime).mockReturnValue(false);
    render(<SettingsGuide />);
    const summary = screen.getByText("Guide et à propos");
    fireEvent.click(summary);
    expect(summary.parentElement).toHaveAttribute("open");
    expect(screen.getByText("Guide d’utilisation")).toBeVisible();
    expect(screen.getByText(/Un OCR externe peut lire/)).toBeVisible();
    expect(screen.getByText(`PDF Editor · Web · ${import.meta.env.VITE_APP_VERSION}`)).toBeVisible();
    expect(getVersion).not.toHaveBeenCalled();
  });

  it("uses the runtime version supplied by Tauri", async () => {
    vi.mocked(isDesktopRuntime).mockReturnValue(true);
    vi.mocked(getVersion).mockResolvedValue("9.8.7");
    render(<SettingsGuide />);
    fireEvent.click(screen.getByText("Guide et à propos"));
    expect(await screen.findByText(/PDF Editor · .* · 9\.8\.7/)).toBeVisible();
  });
});
