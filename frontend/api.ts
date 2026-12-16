export async function getHealth(
  signal?: AbortSignal,
): Promise<{ status: string }> {
  const response = await fetch("/api/health/", { signal });
  if (!response.ok) throw new Error("Service unavailable");
  return response.json();
}
