import { createRouter, createWebHistory } from "vue-router";
import LoginView from "../views/LoginView.vue";
import ResultView from "../views/ResultView.vue";
import { restore, session, failure } from "../auth/session";
export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/login", component: LoginView },
    { path: "/result", component: ResultView },
    { path: "/:pathMatch(.*)*", redirect: "/login" },
  ],
});
router.beforeEach(async (to) => {
  if (
    !to.redirectedFrom ||
    (to.redirectedFrom.path !== "/login" &&
      to.redirectedFrom.path !== "/result")
  )
    await restore();
  if (failure.value) return;
  const path = session.value ? "/result" : "/login";
  if (to.path !== path) return { path, replace: true };
});
