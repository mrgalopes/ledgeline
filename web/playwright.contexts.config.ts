import {defineConfig} from "@playwright/test";

export default defineConfig({
    testDir: "./e2e",
    testMatch: "contextOverview.e2e.ts",
    workers: 1,
    use: {baseURL: "http://localhost:5174", viewport: {width: 1440, height: 1000}, screenshot: "only-on-failure"},
    webServer: [
        {command: "python3 ../fixtures/contexts/serve_overview.py", url: "http://127.0.0.1:5198/", reuseExistingServer: false},
        {
            command: "python3 ../fixtures/contexts/isolated.py node ../node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort",
            url: "http://localhost:5174",
            reuseExistingServer: false,
        },
    ],
});
