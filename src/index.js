// AI Agency Studio — YouTube backend (OAuth + resumable upload)
// Env: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET (Project Secrets), KV binding.

const SCOPES = [
  "https://www.googleapis.com/auth/youtube.upload",
  "https://www.googleapis.com/auth/youtube.readonly",
].join(" ");

function redirectUri(request) {
  const url = new URL(request.url);
  return `${url.origin}/api/yt/callback`;
}

function configured(env) {
  return Boolean(env.GOOGLE_CLIENT_ID && env.GOOGLE_CLIENT_SECRET);
}

async function getAccessToken(env) {
  const refresh = await env.KV.get("yt_refresh_token");
  if (!refresh) return null;
  // Reuse cached access token when still valid.
  const cached = await env.KV.get("yt_access_token");
  const exp = Number((await env.KV.get("yt_access_exp")) || 0);
  if (cached && Date.now() < exp - 60000) return cached;

  const res = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "refresh_token",
      refresh_token: refresh,
      client_id: env.GOOGLE_CLIENT_ID,
      client_secret: env.GOOGLE_CLIENT_SECRET,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data.access_token) throw new Error(data.error_description || "Gagal refresh token Google.");
  await env.KV.put("yt_access_token", data.access_token, { expirationTtl: 3600 });
  await env.KV.put("yt_access_exp", String(Date.now() + (data.expires_in || 3600) * 1000));
  return data.access_token;
}

async function channelInfo(env, token) {
  const res = await fetch("https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true", {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) return null;
  const data = await res.json();
  const ch = data.items?.[0];
  return ch ? { title: ch.snippet.title, id: ch.id } : null;
}

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;

    // ---- Status ----
    if (path === "/api/yt/status" && request.method === "GET") {
      const isCfg = configured(env);
      let connected = false, channel = null;
      if (isCfg && env.KV) {
        connected = Boolean(await env.KV.get("yt_refresh_token"));
        if (connected) {
          try { channel = await channelInfo(env, await getAccessToken(env)); } catch {}
        }
      }
      return json({ configured: isCfg, connected, channel });
    }

    // ---- Start OAuth ----
    if (path === "/api/yt/auth" && request.method === "GET") {
      if (!configured(env)) return json({ error: "GOOGLE_CLIENT_ID/SECRET belum diatur di Project Secrets." }, 400);
      const params = new URLSearchParams({
        client_id: env.GOOGLE_CLIENT_ID,
        redirect_uri: redirectUri(request),
        response_type: "code",
        scope: SCOPES,
        access_type: "offline",
        prompt: "consent",
        state: "ai-agency",
      });
      return Response.redirect(`https://accounts.google.com/o/oauth2/v2/auth?${params}`, 302);
    }

    // ---- OAuth callback ----
    if (path === "/api/yt/callback" && request.method === "GET") {
      const code = url.searchParams.get("code");
      const err = url.searchParams.get("error");
      const back = new URL("/#/youtube", url.origin);
      if (err || !code) return Response.redirect(`${back}?yt=error`, 302);
      const res = await fetch("https://oauth2.googleapis.com/token", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({
          code,
          client_id: env.GOOGLE_CLIENT_ID,
          client_secret: env.GOOGLE_CLIENT_SECRET,
          redirect_uri: redirectUri(request),
          grant_type: "authorization_code",
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.refresh_token) return Response.redirect(`${back}?yt=error`, 302);
      await env.KV.put("yt_refresh_token", data.refresh_token);
      if (data.access_token) {
        await env.KV.put("yt_access_token", data.access_token, { expirationTtl: 3600 });
        await env.KV.put("yt_access_exp", String(Date.now() + (data.expires_in || 3600) * 1000));
      }
      return Response.redirect(`${back}?yt=connected`, 302);
    }

    // ---- Disconnect ----
    if (path === "/api/yt/disconnect" && request.method === "POST") {
      for (const k of ["yt_refresh_token", "yt_access_token", "yt_access_exp"]) await env.KV.delete(k);
      return json({ ok: true });
    }

    // ---- Upload (resumable) ----
    if (path === "/api/yt/upload" && request.method === "POST") {
      if (!configured(env)) return json({ error: "OAuth belum dikonfigurasi (Project Secrets)." }, 400);
      let body;
      try { body = await request.json(); } catch { return json({ error: "Body JSON tidak valid." }, 400); }
      const title = String(body.title || "").slice(0, 100);
      if (!title) return json({ error: "Judul wajib diisi." }, 400);
      if (!body.videoBase64 && !body.videoUrl) return json({ error: "Kirim videoBase64 atau videoUrl." }, 400);

      let accessToken;
      try { accessToken = await getAccessToken(env); }
      catch (e) { return json({ error: String(e.message || e) }, 401); }
      if (!accessToken) return json({ error: "Belum terhubung ke YouTube. Klik 'Hubungkan Google' dulu." }, 401);

      // 1) Initiate resumable session
      const metadata = {
        snippet: {
          title,
          description: String(body.description || "").slice(0, 4800),
          tags: Array.isArray(body.tags) ? body.tags.slice(0, 30) : [],
          categoryId: String(body.categoryId || "28"), // 28 = Science & Technology
        },
        status: {
          privacyStatus: ["public", "unlisted", "private"].includes(body.privacyStatus) ? body.privacyStatus : "private",
          selfDeclaredMadeForKids: false,
        },
      };
      const init = await fetch("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${accessToken}`,
          "Content-Type": "application/json",
          "X-Upload-Content-Length": body.contentLength ? String(body.contentLength) : "",
          "X-Upload-Content-Type": body.contentType || "video/mp4",
        },
        body: JSON.stringify(metadata),
      });
      const sessionUrl = init.headers.get("Location");
      if (!init.ok || !sessionUrl) {
        const t = await init.text();
        return json({ error: `YouTube menolak sesi upload (${init.status}): ${t.slice(0, 400)}` }, 502);
      }

      // 2) Send video bytes
      let bytes;
      if (body.videoUrl) {
        const vr = await fetch(body.videoUrl);
        if (!vr.ok) return json({ error: `Gagal mengambil videoUrl (${vr.status}).` }, 502);
        bytes = new Uint8Array(await vr.arrayBuffer());
      } else {
        const b64 = String(body.videoBase64).replace(/^data:[^;]+;base64,/, "");
        const bin = atob(b64);
        bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      }
      const put = await fetch(sessionUrl, {
        method: "PUT",
        headers: { "Content-Type": body.contentType || "video/mp4" },
        body: bytes,
      });
      const result = await put.json().catch(() => ({}));
      if (!put.ok) return json({ error: `Upload gagal (${put.status})`, detail: result }, 502);
      return json({ ok: true, videoId: result.id, url: `https://youtu.be/${result.id}` });
    }

    // ---- TTS: voiceover via layanan TTS gratis (Edge-TTS) ----
    if (path === "/api/tts" && request.method === "POST") {
      let body;
      try { body = await request.json(); } catch { return json({ error: "Body JSON tidak valid." }, 400); }
      const text = String(body.text || "").trim().slice(0, 1200);
      const voice = ["id-ID-ArdiNeural", "id-ID-GadisNeural"].includes(body.voice) ? body.voice : "id-ID-ArdiNeural";
      if (!text) return json({ error: "Teks wajib diisi." }, 400);
      try {
        const r = await fetch("https://ttsmp3.com/makemp3_new.php", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ lang: "id-ID", voice, text }),
        });
        const urlText = (await r.text()).trim();
        if (!/^https?:\/\//.test(urlText)) throw new Error("Layanan TTS tidak menghasilkan audio.");
        const audio = await fetch(urlText);
        const buf = await audio.arrayBuffer();
        return new Response(buf, { headers: { "Content-Type": "audio/mpeg" } });
      } catch (e) {
        return json({ error: `TTS gagal: ${String(e.message || e)}` }, 502);
      }
    }

    // ---- Ambil refresh token (untuk GitHub Secret YT_REFRESH_TOKEN) ----
    if (path === "/api/yt/refresh-token" && request.method === "GET") {
      const rt = env.KV ? await env.KV.get("yt_refresh_token") : null;
      if (!rt) return json({ error: "Belum terhubung ke Google. Klik Hubungkan Google dulu." }, 401);
      return json({ refreshToken: rt });
    }

    // ---- Agent (GitHub Actions) log & evaluasi ----
    if (path === "/api/agent/log" && (request.method === "POST" || request.method === "GET")) {
      if (request.method === "GET") {
        const logs = JSON.parse((await env.KV.get("agent_logs")) || "[]");
        const lastRun = await env.KV.get("agent_last_run");
        const runs = Number((await env.KV.get("agent_runs")) || 0);
        const videos = JSON.parse((await env.KV.get("agent_videos")) || "[]");
        return json({ logs: logs.slice(-30), lastRun, runs, videos: videos.slice(-12).reverse() });
      }
      try {
        const body = await request.json();
        const logs = JSON.parse((await env.KV.get("agent_logs")) || "[]");
        logs.push({ ts: body.ts || new Date().toISOString(), msg: String(body.msg || "").slice(0, 300) });
        await env.KV.put("agent_logs", JSON.stringify(logs.slice(-60)));
        await env.KV.put("agent_last_run", new Date().toISOString());
        return json({ ok: true });
      } catch { return json({ error: "body tidak valid" }, 400); }
    }

    if (path === "/api/agent/evaluate" && request.method === "POST") {
      // Agent selesai run: catat statistik sederhana untuk dashboard.
      // Body boleh berisi { videoId } — kalau ada, video itu ditambahkan ke daftar terupload.
      let videoId = "";
      try { videoId = String((await request.json())?.videoId || ""); } catch {}
      const runs = Number((await env.KV.get("agent_runs")) || 0) + 1;
      await env.KV.put("agent_runs", String(runs));
      await env.KV.put("agent_last_run", new Date().toISOString());
      if (videoId) {
        const videos = JSON.parse((await env.KV.get("agent_videos")) || "[]");
        videos.push({ id: videoId, url: `https://youtu.be/${videoId}`, ts: new Date().toISOString() });
        await env.KV.put("agent_videos", JSON.stringify(videos.slice(-60)));
      }
      return json({ ok: true, runs });
    }

    // Static assets / SPA fallback
    return env.ASSETS ? env.ASSETS.fetch(request) : new Response("Not found", { status: 404 });
  },
};
