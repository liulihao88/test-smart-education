import { createApp } from "vue";
import ElementPlus from "element-plus";
import "element-plus/dist/index.css";
import SybzComponents from "sybz-components";
import "sybz-components/style.css";
import { router } from "./router";
import App from "./App.vue";
import "./style.css";
createApp(App)
  .use(ElementPlus)
  .use(SybzComponents, { theme: "sybz" })
  .use(router)
  .mount("#app");
