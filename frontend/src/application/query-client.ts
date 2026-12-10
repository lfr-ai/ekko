import { QueryClient } from "@tanstack/react-query";

const _MUTATION_RETRY_COUNT = 0;
const _QUERY_RETRY_COUNT = 1;
const _STALE_TIME_MS = 60_000;
const _GC_TIME_MS = 300_000;

export const applicationQueryClient = new QueryClient({
  defaultOptions: {
    mutations: {
      retry: _MUTATION_RETRY_COUNT,
    },
    queries: {
      gcTime: _GC_TIME_MS,
      refetchOnWindowFocus: false,
      retry: _QUERY_RETRY_COUNT,
      staleTime: _STALE_TIME_MS,
    },
  },
});
