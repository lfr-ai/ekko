import { RotateCcwIcon, TriangleAlertIcon } from "lucide-react";
import type { FallbackProps } from "react-error-boundary";
import { Alert, AlertDescription, AlertTitle } from "@/presentation/components/ui/alert";
import { Button } from "@/presentation/components/ui/button";

export function ErrorFallback({ resetErrorBoundary }: FallbackProps): React.JSX.Element {
  return (
    <main className="mx-auto flex min-h-svh max-w-md flex-col justify-center gap-4 p-6">
      <Alert variant="destructive">
        <TriangleAlertIcon aria-hidden="true" />
        <AlertTitle>Something went wrong</AlertTitle>
        <AlertDescription>An unexpected error stopped the page. Try again.</AlertDescription>
      </Alert>
      <Button className="self-start" onClick={() => resetErrorBoundary()} type="button">
        <RotateCcwIcon aria-hidden="true" />
        Try again
      </Button>
    </main>
  );
}
