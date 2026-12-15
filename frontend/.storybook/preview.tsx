import "@fontsource-variable/inter";
import "../src/presentation/styles/tailwind.css";
import type { Decorator, Preview } from "@storybook/react-vite";
import { Toaster } from "@/presentation/components/ui/sonner";

const _withAppProviders: Decorator = (Story) => (
  <>
    <Story />
    <Toaster />
  </>
);

const preview: Preview = {
  decorators: [_withAppProviders],
  parameters: {
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
    a11y: {
      config: {
        rules: [{ id: "color-contrast", enabled: true }],
      },
    },
  },
};

export default preview;
