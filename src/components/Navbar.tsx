import { onMount, createEffect, createSignal, type Component } from "solid-js";
import { useScroll } from "solidjs-use";
import ToggleToc from "@components/ToggleToc";

export const Navbar: Component<{
  activePage?: string;
  hasToc?: boolean;
}> = (props) => {
  // always light by default. Dark only lasts while browsing this tab
  // (sessionStorage), so every new visit starts light again.
  const [isDark, setIsDark] = createSignal(
    typeof document !== "undefined" && document.documentElement.classList.contains("dark")
  );
  const setDark = (dark: boolean) => {
    setIsDark(dark);
    // brief colour fade instead of a hard snap
    const root = document.documentElement;
    root.classList.add("theme-fade");
    root.classList.toggle("dark", dark);
    window.setTimeout(() => root.classList.remove("theme-fade"), 350);
    if (dark) sessionStorage.setItem("theme", "dark");
    else sessionStorage.removeItem("theme");
  };
  const [isFixed, setIsFixed] = createSignal(false);
  const [isVisible, setIsVisible] = createSignal(false);

  let navbar: HTMLElement | undefined = undefined;

  onMount(() => {
    const { y, directions } = useScroll(document);

    createEffect(() => {
      if (directions.top) {
        // scrolling up
        if (y() > 0 && isFixed()) setIsVisible(true);
        else {
          setIsVisible(false);
          setIsFixed(false);
        }
      } else if (directions.bottom) {
        // scrolling down
        setIsVisible(false);
        if (navbar && y() > navbar.offsetHeight) setIsFixed(true);
      }
    });
  });

  return (
    <header
      ref={navbar}
      class={`z-30 w-full h-16 hstack justify-between bg-c/80 backdrop-blur-sm font-ui px-4 md:px-5 ${
        isFixed() && "fixed -top-16 left-0 transition duration-300 border-b border-c/30"
      } ${isVisible() && "translate-y-full shadow-sm"} ${
        !isFixed() && !isVisible() && "absolute top-0 left-0"
      }`}
    >
      <a font-medium text="c-light hover:c-dark" href="/" class="transition-all duration-200">
        <span text-lg letter-spacing="-0.02em">Home</span>
        <div i-fa6-solid:angle-right class="prompt inline-block" />
      </a>

      <nav hstack space-x-5>
        <a nav-item href="/projects" title="Projects">
          <span class={`${props.activePage === "projects" ? 'text-c-dark font-medium' : ''}`}>
            Projects
          </span>
        </a>

        <a nav-item href="/writings" title="Writings">
          <span class={`${props.activePage === "writings" ? 'text-c-dark font-medium' : ''}`}>
            Writings
          </span>
        </a>

        <a nav-item href="/misc" title="Misc">
          <span class={`${props.activePage === "misc" ? 'text-c-dark font-medium' : ''}`}>
            Misc
          </span>
        </a>
        
        {/* <a nav-item href="/search" title="Search">
          <span i-uil:search />
        </a> */}

        <button
          nav-item
          class="!bg-transparent !border-0 cursor-pointer p-0"
          title={isDark() ? "Switch to light mode" : "Switch to dark mode"}
          aria-label="Toggle dark mode"
          onClick={() => setDark(!isDark())}
        >
          <div i="carbon-sun dark:carbon-moon" class="text-lg" />
        </button>

        {props.hasToc && <ToggleToc />}
      </nav>
    </header>
  );
};

export default Navbar;
