export default {
  name: "AI Agency Studio",
  tagline: "Produksi video AI untuk YouTube — dari ide sampai terupload.",
  icon: "bolt",
  look: "studio",
  currency: "USD",
  storageKey: "aiagency-2",

  types: {
    video: {
      label: "Video",
      plural: "Video",
      fields: {
        title: { type: "text", label: "Judul Video", required: true, placeholder: "cth: 5 Tools AI Gratis untuk Kerja Kantoran" },
        niche: { type: "select", label: "Kategori AI", options: ["Tools AI", "AI News", "Tutorial AI", "AI untuk Bisnis", "AI Coding", "Eksperimen AI"], tones: ["blue", "violet", "green", "amber", "red", "gray"], default: "Tools AI" },
        status: { type: "select", label: "Tahap Produksi", options: ["Ide", "Skrip", "Voiceover", "Visual", "Editing", "Siap Upload", "Terpublish"], tones: ["gray", "blue", "violet", "amber", "amber", "green", "green"], default: "Ide" },
        progress: { type: "number", label: "Progres %", unit: "%", min: 0, max: 100, default: 0 },
        scheduled: { type: "date", label: "Jadwal Upload", default: "today" },
        youtubeUrl: { type: "text", label: "URL YouTube", placeholder: "https://youtube.com/watch?v=..." },
        views: { type: "number", label: "Views", min: 0, default: 0 },
        notes: { type: "longtext", label: "Skrip / Catatan Agen" },
      },
      sample: [],
    },
  },

  screens: [
    {
      name: "Studio",
      icon: "home",
      blocks: [
        { block: "cleanupSamples", type: "video" },
        {
          block: "stats",
          type: "video",
          items: [
            { label: "Total Video", calc: "count", hint: "di pipeline" },
            { label: "Diproduksi", calc: "count", where: { status: ["Ide", "Skrip", "Voiceover", "Visual", "Editing"] }, hint: "sedang berjalan" },
            { label: "Siap Upload", calc: "count", where: { status: "Siap Upload" }, hint: "menunggu publisher" },
            { label: "Terpublish", calc: "count", where: { status: "Terpublish" }, hint: "live di YouTube" },
          ],
        },
        { block: "pipeline", type: "video", title: "Pipeline Produksi" },
        { block: "autoPanel", type: "video", title: "Full Auto — Agent Harian" },
        { block: "aiStudio", type: "video", title: "AI Studio — Kerjakan Ide Kamu" },
        { block: "ideaStudio", type: "video", title: "Idea Studio" },
      ],
    },
    {
      name: "Tim Agen",
      icon: "user",
      blocks: [
        { block: "agents", type: "video", title: "Tim AI Agency" },
        { block: "chart", type: "video", title: "Video per Tahap", by: "status", half: true },
        { block: "chart", type: "video", title: "Video per Kategori", by: "niche", half: true },
      ],
    },
    {
      name: "Produksi",
      icon: "list",
      blocks: [
        {
          block: "list",
          type: "video",
          title: "Semua Video",
          show: ["niche", "status", "progress", "scheduled"],
          group: "status",
          sort: "scheduled",
          search: true,
          filters: ["niche", "status"],
          empty: "Belum ada video. Buat ide pertama di Idea Studio (tab Studio).",
        },
      ],
    },
    {
      name: "YouTube",
      icon: "bolt",
      blocks: [
        { block: "youtubePanel", type: "video", title: "Koneksi YouTube" },
        { block: "list", type: "video", title: "Terpublish", layout: "table", where: { status: "Terpublish" }, show: ["youtubeUrl", "views", "scheduled"], add: false, empty: "Belum ada video terpublish." },
      ],
    },
  ],
};
