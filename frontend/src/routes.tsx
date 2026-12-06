import { createBrowserRouter } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { DraftsPage } from "@/features/drafts/DraftsPage";
import { LandingPage } from "@/features/landing/LandingPage";
import { ProfilePage } from "@/features/onboarding/ProfilePage";
import { PeoplePage } from "@/features/people/PeoplePage";
import { SettingsPage } from "@/features/settings/SettingsPage";
import { TrackerPage } from "@/features/tracker/TrackerPage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <LandingPage />,
  },
  {
    element: <AppShell />,
    children: [
      { path: "/people", element: <PeoplePage /> },
      { path: "/drafts", element: <DraftsPage /> },
      { path: "/tracker", element: <TrackerPage /> },
      { path: "/profile", element: <ProfilePage /> },
      { path: "/settings", element: <SettingsPage /> },
    ],
  },
]);

