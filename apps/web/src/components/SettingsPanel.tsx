import { useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { useFloatingPosition } from "../hooks/useFloatingPosition";
import { useLocale, type Locale } from "../viewer/locale";
import { SettingsGuide } from "./SettingsGuide";
import { ToolbarIcon } from "./ToolbarIcon";

export function SettingsPanel({ children, onClose, onLocale, author, onAuthor, onReset, resetDisabled }: {
  children: ReactNode;
  onClose: () => void;
  onLocale: (value: Locale) => void;
  author: string;
  onAuthor: (value: string) => void;
  onReset: () => void;
  resetDisabled: boolean;
}) {
  const { locale, t } = useLocale();
  const panel = useRef<HTMLElement>(null);
  const trigger = document.querySelector<HTMLElement>(".tool-rail__settings");
  useFloatingPosition(true, trigger, panel, "right-start");
  const close = useRef<HTMLButtonElement>(null);
  useEffect(() => { close.current?.focus(); }, []);
  return createPortal(<section ref={panel} className="floating-surface settings-panel" role="dialog" aria-label={t("Paramètres")}
    onKeyDown={(event) => {
      if (event.key === "Escape" && !event.defaultPrevented) { event.stopPropagation(); onClose(); }
    }}>
    <header><h2>{t("Paramètres")}</h2>
      <button ref={close} type="button" aria-label={t("Fermer les paramètres")} onClick={onClose}>×</button></header>
    <fieldset>
      <legend>{t("Général")}</legend>
      <label>{t("Langue de l’interface")}
        <select value={locale} onChange={(event) => onLocale(event.currentTarget.value === "en" ? "en" : "fr")}>
          <option value="fr">{t("Français")}</option><option value="en">English</option>
        </select>
      </label>
      <label>{t("Auteur par défaut des commentaires")}
        <input maxLength={200} value={author} onChange={(event) => onAuthor(event.currentTarget.value)} />
      </label>
      <button type="button" className="danger-button" disabled={resetDisabled} onClick={onReset}>
        <ToolbarIcon name="settings" className="danger-button__icon" />
        {t("Réinitialiser les données locales")}
      </button>
    </fieldset>
    <fieldset><legend>{t("Apparence")}</legend>{children}</fieldset>
    <SettingsGuide />
  </section>, document.body);
}
