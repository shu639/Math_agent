import AppLayout from "@/components/AppLayout.vue";
import { createRouter, createWebHistory } from "vue-router";
import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  {
    path: "/login",
    component: () => import("@/pages/login/index.vue"),
  },
  {
    path: "/auth/callback",
    component: () => import("@/pages/auth/callback.vue"),
  },
  // 内页统一套 AppLayout
  {
    path: "/",
    component: AppLayout,
    children: [
      { path: "", redirect: "/solution" },
      {
        path: "solution",
        component: () => import("@/pages/solution/index.vue"),
        meta: { keepAlive: true },
      },
      {
        path: "knowledge",
        component: () => import("@/pages/knowledge/index.vue"),
      },
      {
        path: "apikeys",
        component: () => import("@/pages/apikeys/index.vue"),
      },
      {
        path: "settings",
        component: () => import("@/pages/settings/index.vue"),
      },
      { path: ":pathMatch(.*)*", redirect: "/solution" },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 };
  },
});

export default router;
