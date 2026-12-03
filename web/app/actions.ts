"use server";

import { refresh } from "next/cache";
import { postFeedback, postReplayNext, type ReplayResult } from "@/lib/api";

// These run on the server. The browser only ever talks to Next.js,
// so the FastAPI service does not need to be public.

export type ReplayOutcome =
  | { ok: true; results: ReplayResult[]; finished: boolean }
  | { ok: false; error: string };

export async function replayTransactions(customerId: number, count: number): Promise<ReplayOutcome> {
  const results: ReplayResult[] = [];
  let finished = false;

  try {
    for (let i = 0; i < count; i++) {
      try {
        results.push(await postReplayNext(customerId));
      } catch (error) {
        // 404 = this customer's queue is empty
        if (error instanceof Error && error.message.includes("API 404")) {
          finished = true;
          break;
        }
        throw error;
      }
    }
  } catch (error) {
    return { ok: false, error: error instanceof Error ? error.message : String(error) };
  } finally {
    refresh();
  }

  return { ok: true, results, finished };
}

export async function answerAlert(transactionId: number, wasMe: boolean) {
  await postFeedback(transactionId, wasMe);
  refresh();
}