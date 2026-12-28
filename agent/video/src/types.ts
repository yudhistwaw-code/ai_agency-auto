export type Mood = "terkejut" | "sedih" | "hangat" | "lucu" | "semangat" | "netral";

export type SceneData = {
  /** Narasi scene — ditampilkan sebagai caption karaoke per kata. */
  text: string;
  /** Emosi scene; menentukan palet warna & ekspresi karakter 2D. */
  mood: Mood;
  /** Nama file audio relatif terhadap folder public/, cth "audio/scene0.wav". Kosong = tanpa suara. */
  audio: string;
  /** Durasi scene dalam frame (dihitung agent dari durasi voiceover x fps). */
  frames: number;
  /** Label kecil opsional, cth "BAGIAN 1/4". */
  label?: string;
};

export type ShortProps = {
  title: string;
  scenes: SceneData[];
  fps: number;
  /** Seed untuk variasi dekorasi background. */
  seed?: number;
};
