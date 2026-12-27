import DefaultTheme from "vitepress/theme";
import { enhanceAppWithTabs } from "vitepress-plugin-tabs/client";
import type { Theme } from "vitepress";
import Clip from "./Clip.vue";
import Home from "./Home.vue";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "./style.css";

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    enhanceAppWithTabs(app);
    app.component("Home", Home);
    app.component("Clip", Clip);
  },
} satisfies Theme;
