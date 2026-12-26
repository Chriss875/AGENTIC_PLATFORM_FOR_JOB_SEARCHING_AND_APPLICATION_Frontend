// Runs before each page loads and sends signed-out visitors to /sign-in.
// The rules live in the `authorized` callback in auth.ts.
export { auth as proxy } from "@/auth";

export const config = {
  // Every page except the sign-in API, Next.js internals and static files.
  matcher: ["/((?!api/auth|_next/static|_next/image|favicon.ico|.*\\.(?:png|jpg|jpeg|svg|webp|ico)$).*)"],
};
