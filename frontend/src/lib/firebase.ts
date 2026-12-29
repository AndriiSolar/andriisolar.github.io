/**
 * Initialisierung des offiziellen Firebase Web SDKs für Authentication (Google & E-Mail/Passwort).
 * Hinweis: Firebase Web API Keys sind öffentliche Client-Identifier; die Autorisierung erfolgt
 * ausschließlich serverseitig über kryptographisch verifizierte JWTs und Firestore-RBAC.
 */

import { initializeApp, getApps, type FirebaseApp } from "firebase/app";
import {
  GoogleAuthProvider,
  createUserWithEmailAndPassword,
  getAuth,
  onIdTokenChanged,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut,
  type Auth,
  type User,
} from "firebase/auth";

const firebaseConfig = {
  apiKey:
    (import.meta.env.VITE_FIREBASE_API_KEY as string | undefined) ??
    "AIzaSyDpsIrUvXuqCpGDDkj6bpSjgHw9gSzDSgE",
  authDomain:
    (import.meta.env.VITE_FIREBASE_AUTH_DOMAIN as string | undefined) ??
    "zvg-portal-saas.firebaseapp.com",
  projectId:
    (import.meta.env.VITE_FIREBASE_PROJECT_ID as string | undefined) ??
    "zvg-portal-saas",
  storageBucket:
    (import.meta.env.VITE_FIREBASE_STORAGE_BUCKET as string | undefined) ??
    "zvg-portal-saas.firebasestorage.app",
  messagingSenderId:
    (import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID as string | undefined) ??
    "1095112282539",
  appId:
    (import.meta.env.VITE_FIREBASE_APP_ID as string | undefined) ??
    "1:1095112282539:web:ab26dcc163c1c4aae382ee",
};

let cachedAuth: Auth | null = null;

export function getFirebaseAuth(): Auth | null {
  if (import.meta.env.MODE === "test") {
    return null;
  }
  if (cachedAuth) {
    return cachedAuth;
  }
  const app: FirebaseApp = getApps()[0] ?? initializeApp(firebaseConfig);
  cachedAuth = getAuth(app);
  return cachedAuth;
}

export async function signInWithGooglePopup(): Promise<User> {
  const auth = getFirebaseAuth();
  if (!auth) {
    throw new Error("Firebase Auth ist im Testmodus deaktiviert.");
  }
  const provider = new GoogleAuthProvider();
  provider.setCustomParameters({ prompt: "select_account" });
  const cred = await signInWithPopup(auth, provider);
  return cred.user;
}

export async function signInEmailPassword(email: string, password: string): Promise<User> {
  const auth = getFirebaseAuth();
  if (!auth) {
    throw new Error("Firebase Auth ist im Testmodus deaktiviert.");
  }
  const cred = await signInWithEmailAndPassword(auth, email, password);
  return cred.user;
}

export async function registerEmailPassword(email: string, password: string): Promise<User> {
  const auth = getFirebaseAuth();
  if (!auth) {
    throw new Error("Firebase Auth ist im Testmodus deaktiviert.");
  }
  const cred = await createUserWithEmailAndPassword(auth, email, password);
  return cred.user;
}

export async function logoutFirebase(): Promise<void> {
  const auth = getFirebaseAuth();
  if (auth) {
    await signOut(auth);
  }
}

export function observeAuthToken(
  callback: (payload: { user: User | null; token: string | null }) => void
): () => void {
  const auth = getFirebaseAuth();
  if (!auth) {
    callback({ user: null, token: null });
    return () => {};
  }
  return onIdTokenChanged(auth, async (user) => {
    if (!user) {
      callback({ user: null, token: null });
      return;
    }
    const token = await user.getIdToken();
    callback({ user, token });
  });
}
