import type { Meta, StoryObj } from "@storybook/react-vite";
import { expect, fn } from "storybook/test";
import { PromptCatalogPanel } from "@/presentation/components/prompt-catalog-panel";
import { fail, loadCatalog, loadEmptyCatalog, neverResolve } from "./fixtures";

const meta = {
  title: "Features/PromptCatalogPanel",
  component: PromptCatalogPanel,
  parameters: { layout: "padded" },
  args: { loadCatalog: fn(loadCatalog) },
} satisfies Meta<typeof PromptCatalogPanel>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Loaded: Story = {};

export const WithContent: Story = {
  play: async ({ args, canvas, userEvent }) => {
    await userEvent.click(await canvas.findByRole("switch", { name: "Show content" }));
    await expect(await canvas.findByText("You are a concise summarizer.")).toBeVisible();
    await expect(args.loadCatalog).toHaveBeenLastCalledWith(true);
  },
};

export const Empty: Story = { args: { loadCatalog: fn(loadEmptyCatalog) } };

export const Loading: Story = { args: { loadCatalog: fn(neverResolve) } };

export const Unavailable: Story = { args: { loadCatalog: fn(fail) } };
