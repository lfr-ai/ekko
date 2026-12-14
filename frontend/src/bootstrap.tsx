import "@fontsource-variable/inter";
import "@/presentation/styles/tailwind.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { ErrorBoundary } from "react-error-boundary";
import { apiClient } from "@/infrastructure/api";
import { ErrorFallback } from "@/presentation/components/error-fallback";
import { Toaster } from "@/presentation/components/ui/sonner";
import { HomePage } from "@/presentation/pages";

const _ROOT_ELEMENT = document.getElementById("root");
if (!_ROOT_ELEMENT) throw new Error("EKKO cannot start because the #root element is missing.");

createRoot(_ROOT_ELEMENT).render(
  <StrictMode>
    <ErrorBoundary FallbackComponent={ErrorFallback}>
      <HomePage
        streamRecording={apiClient.streamRecording}
        startRecording={apiClient.startRecording}
        stopRecording={apiClient.stopRecording}
        summarizeChunks={apiClient.summarizeChunks}
        stopOnUnload={apiClient.beaconStopRecording}
      />
      <Toaster />
    </ErrorBoundary>
  </StrictMode>,
);
