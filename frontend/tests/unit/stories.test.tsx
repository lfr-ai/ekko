import type { Meta, StoryObj } from "@storybook/react-vite";
import { composeStories, setProjectAnnotations } from "@storybook/react-vite";
import { describe, it } from "vitest";
import preview from "../../.storybook/preview";

type StoryModule = { default: Meta } & Record<string, StoryObj>;

// Smoke-renders every story with the Storybook preview providers and runs its play function.
const _STORY_MODULES = import.meta.glob<StoryModule>("../../.storybook/stories/*.stories.tsx", {
  eager: true,
});

setProjectAnnotations(preview);

describe.each(Object.entries(_STORY_MODULES))("%s", (_path, storyModule) => {
  it.each(Object.entries(composeStories(storyModule)))("%s", async (_name, story) => {
    await story.run();
  });
});
