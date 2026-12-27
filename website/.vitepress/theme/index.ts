import DefaultTheme from "vitepress/theme";
import { enhanceAppWithTabs } from "vitepress-plugin-tabs/client";
import type { Theme } from "vitepress";
import Home from "./Home.vue";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "./style.css";

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    enhanceAppWithTabs(app);
    app.component("Home", Home);
    // the videos that loop like a GIF stay still for those who asked for less motion
    if (typeof document !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document.addEventListener("play", (e) => {
        if (e.target instanceof HTMLVideoElement && e.target.matches(".gif")) e.target.pause();
      }, true);
    }
  },
} satisfies Theme;
