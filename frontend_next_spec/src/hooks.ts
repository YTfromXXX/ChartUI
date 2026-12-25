import { gql, useQuery, useSubscription } from "@apollo/client";
import type { BmiTelemetryInput } from "./generated/schema-types";
import {
  LUNA6_ASK, PACKAGE_OVERVIEW, RING_DEMO, RING_OPT_IN, SIGNATURE_BADGES, STREAM_BEATS, TITLE_CALL_BEAT,
  type Luna6AskResult, type PackageOverviewResult, type RingDemoResult, type RingOptInResult, type SignatureBadgesResult,
  type StreamBeatsResult, type TitleCallBeatResult,
} from "./generated/operations";

export const usePackageOverview = () => useQuery<PackageOverviewResult>(gql(PACKAGE_OVERVIEW));
export const useSignatureBadges = () => useQuery<SignatureBadgesResult>(gql(SIGNATURE_BADGES));
export const useTitleCallBeat = (i: number) => useQuery<TitleCallBeatResult, { i: number }>(gql(TITLE_CALL_BEAT), { variables: { i } });
export const useStreamBeats = (i: number) => useSubscription<StreamBeatsResult, { i: number }>(gql(STREAM_BEATS), { variables: { i } });

/** The ring without consent is the server's fixed DEMO value. Only with consent is an input sent. */
export function useOverlayRing(consent: boolean, input?: Omit<BmiTelemetryInput, "consent">) {
  const demo = useQuery<RingDemoResult>(gql(RING_DEMO), { skip: consent });
  const optIn = useQuery<RingOptInResult, { in: BmiTelemetryInput }>(gql(RING_OPT_IN), { skip: !consent, variables: { in: { consent: true, ...input } } });
  return consent ? { ...optIn, ring: optIn.data?.overlayRing } : { ...demo, ring: demo.data?.overlayRing };
}

/** luna-6 search: offline answer from the local endpoint. Nothing is sent until the viewer types a question. */
export const useLuna6Ask = (q: string) => useQuery<Luna6AskResult, { q: string }>(gql(LUNA6_ASK), { variables: { q }, skip: q.trim() === "" });
