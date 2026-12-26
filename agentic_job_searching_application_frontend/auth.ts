// Sign-in setup (Auth.js). Google reads AUTH_GOOGLE_ID and AUTH_GOOGLE_SECRET
// from .env.local by itself, so no keys appear in this file.
import NextAuth from "next-auth";
import Google from "next-auth/providers/google";

export const { handlers, auth, signIn, signOut } = NextAuth({
  providers: [Google],
  pages: { signIn: "/sign-in" },
  callbacks: {
    // Runs in proxy.ts before every page: decides who may open what.
    authorized({ auth: session, request }) {
      const signedIn = Boolean(session?.user);
      const onSignInPage = request.nextUrl.pathname.startsWith("/sign-in");
      if (onSignInPage) {
        // Someone already signed in has no reason to see the sign-in page.
        return signedIn ? Response.redirect(new URL("/", request.nextUrl)) : true;
      }
      return signedIn; // false sends them to /sign-in
    },
  },
});
