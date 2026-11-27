import type { APIRoute } from "astro";
import { load, slim } from "../../lib/data";

// Slim copy of places.json for client-side filtering on /llocs.
export const GET: APIRoute = () =>
  new Response(JSON.stringify(load().places.map(slim)), { headers: { "Content-Type": "application/json" } });
