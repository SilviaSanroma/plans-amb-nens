import type { APIRoute } from "astro";
import { load, slim } from "../../lib/data";

// Slim copy of events.json for client-side filtering on the home page.
export const GET: APIRoute = () =>
  new Response(JSON.stringify(load().events.map(slim)), { headers: { "Content-Type": "application/json" } });
