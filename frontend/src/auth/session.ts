import { ref } from "vue";
import { ApiError, describe, me, type Session } from "../api/auth";
export const session = ref<Session | null>(null);
export const failure = ref("");
export const checking = ref(true);
export async function restore() {
  checking.value = true;
  failure.value = "";
  try {
    session.value = await me();
    if (!session.value.user) throw new Error();
  } catch (e) {
    if (e instanceof ApiError && e.code === "AUTH_UNAUTHENTICATED")
      session.value = null;
    else failure.value = describe(e);
  } finally {
    checking.value = false;
  }
}
