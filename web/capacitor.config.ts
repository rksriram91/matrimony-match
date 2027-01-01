// Capacitor configuration for packaging the React PWA into a native Android APK/AAB.
// Usage:
//   cd web
//   npm install @capacitor/core @capacitor/cli @capacitor/android
//   VITE_API_BASE=https://<your-cloud-run-url> npm run build
//   npx cap add android && npx cap sync android && npx cap open android
const config = {
  appId: "com.jadhagamlab.app",
  appName: "Jadhagam Lab",
  webDir: "dist",
  server: {
    androidScheme: "https",
  },
};

export default config;
