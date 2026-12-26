import "./Layout.css";

export default function Layout({
  children,
  variant = "app",
  header,
  navigation,
  bottomNavigation,
  navigationLabel = "Primary navigation",
  bottomNavigationLabel = "Primary tabs",
  mainId = "main-content",
  className = "",
}) {
  const classNames = ["yg-layout", `yg-layout--${variant}`, className].filter(Boolean).join(" ");

  return (
    <div className={classNames}>
      <a
        className="yg-layout__skip-link"
        href={`#${mainId}`}
        onClick={(event) => {
          event.preventDefault();
          document.getElementById(mainId)?.focus();
        }}
      >
        Skip to content
      </a>
      {header ? <header className="yg-layout__header">{header}</header> : null}
      {navigation ? (
        <nav className="yg-layout__navigation" aria-label={navigationLabel}>
          {navigation}
        </nav>
      ) : null}
      <main className="yg-layout__main" id={mainId} tabIndex="-1">
        {children}
      </main>
      {bottomNavigation ? (
        <nav className="yg-layout__bottom-navigation" aria-label={bottomNavigationLabel}>
          {bottomNavigation}
        </nav>
      ) : null}
    </div>
  );
}
