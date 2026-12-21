export type VideoLang = "en" | "zh";

export type SiteVideo = { src: string; poster: string; youtubeUrl: string; playLabel: string };

export const YOUTUBE_CHANNEL_URL = "https://www.youtube.com/@IdentificationIDGlobal";

// YouTube is blocked in mainland China: videos always play from our own files, YouTube is only a secondary link.
export const INTRO_VIDEOS: Record<VideoLang, SiteVideo> = {
  en: {
    src: "/video/intro-en.mp4",
    poster: "/video/intro-en-poster.jpg",
    youtubeUrl: "https://youtu.be/tmvOkLJaNEI",
    playLabel: "Play the video",
  },
  zh: {
    src: "/video/intro-zh.mp4",
    poster: "/video/intro-zh-poster.jpg",
    youtubeUrl: "https://youtu.be/PyMGiMr-n5w",
    playLabel: "播放视频",
  },
};

export const TUTORIAL_VIDEOS: Record<VideoLang, SiteVideo> = {
  en: {
    src: "/video/tutorial.mp4",
    poster: "/video/tutorial-poster.jpg",
    youtubeUrl: "https://youtu.be/1oBjqH37JCM",
    playLabel: "Play the video guide",
  },
  zh: {
    src: "/video/tutorial-zh.mp4",
    poster: "/video/tutorial-zh-poster.jpg",
    youtubeUrl: "https://youtu.be/R0ICoqVbPjI",
    playLabel: "播放视频教程",
  },
};
