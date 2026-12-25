import { ApolloClient, HttpLink, InMemoryCache, split } from "@apollo/client";
import { GraphQLWsLink } from "@apollo/client/link/subscriptions";
import { getMainDefinition } from "@apollo/client/utilities";
import { createClient } from "graphql-ws";
import type { ChairMode } from "./constants";

// No key is read here. Endpoints come from public (non-secret) env vars; a paid chair, if any, sits behind the gateway and holds its own key.
// Next.js inlines NEXT_PUBLIC_* only when they are written out in full, so each one is referenced literally.
function endpoints(mode: ChairMode): { http: string; ws: string } {
  if (mode === "luna6") {
    return {
      http: process.env.NEXT_PUBLIC_LOCAL_GRAPHQL_URL ?? "http://127.0.0.1:4010/graphql",
      ws: process.env.NEXT_PUBLIC_LOCAL_GRAPHQL_WS_URL ?? "ws://127.0.0.1:4010/graphql",
    };
  }
  return {
    http: process.env.NEXT_PUBLIC_GRAPHQL_URL ?? "http://127.0.0.1:4000/graphql",
    ws: process.env.NEXT_PUBLIC_GRAPHQL_WS_URL ?? "ws://127.0.0.1:4000/graphql",
  };
}

export function makeClient(mode: ChairMode): ApolloClient<unknown> {
  const { http, ws } = endpoints(mode);
  const httpLink = new HttpLink({ uri: http });
  const link =
    typeof window === "undefined"
      ? httpLink
      : split(
          ({ query }) => {
            const d = getMainDefinition(query);
            return d.kind === "OperationDefinition" && d.operation === "subscription";
          },
          new GraphQLWsLink(createClient({ url: ws })),
          httpLink,
        );
  return new ApolloClient({ link, cache: new InMemoryCache() });
}
