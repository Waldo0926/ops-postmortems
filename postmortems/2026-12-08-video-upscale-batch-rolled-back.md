# Rolling back 7 of 11 AI upscaled product videos after checking frames 1:1

**Date:** 2026-12-05 to 2026-12-08
**Where:** the office GPU server at my internship (one RTX 4000 Ada, 20 GB), upscaling old product demo videos to 4K for the NAS and the product pages
**Impact:** 7 videos with visible artifacts were live on the NAS and product pages for up to a day before I caught them. All were restored byte for byte from backup.
**中文版:** [2026-12-08-video-upscale-batch-rolled-back.zh-CN.md](2026-12-08-video-upscale-batch-rolled-back.zh-CN.md)

## Background

The company had 92 demo videos across the NAS and the old website, many of them 480p or 720p. After hashing the streams to remove duplicates, 53 low resolution videos were left. I set up a batch job in ComfyUI to bring them to 4K.

Before touching anything I copied all the originals to a backup folder on the NAS. That turned out to be the most important step.

## Timeline

* **12-05:** tried FlashVSR+ Turbo first. It bent the Chinese text in slide style videos, so I dropped it. Built a SeedVR2 3B plus RealESRGAN pipeline instead, and the first 2 true 4K videos went live.
* **12-07 early morning:** switched to a two stage pipeline (SeedVR2 3B to 1080p, then RealESRGAN x2 to 4K) and finished 2 more.
* **12-07 midday to 12-08 morning:** to go faster, I swapped stage 2 for a SPAN model. 7 more videos finished overnight and replaced the originals. During this run `torch.compile` kept falling back to eager mode because the container had no `g++`.
* **12-08 08:53 to 12:50:** I checked all 11 finished videos by pulling exact frames and viewing them at 1:1 pixels.

## What the frame check found

The 4 videos from the SeedVR2 plus RealESRGAN runs were clean. The 7 others had problems that were easy to miss when watching at normal size:

* wavy, jagged edges and colour stains on white Chinese titles
* small English UI labels turned into nonsense, for example "Director" became "Dhrctor"
* ghosting on fast drone movement and vertical banding
* blotchy flat backgrounds
* files that grew to 200 to 493 MB, too big for a web page

## Fix

* Stopped the batch job and freed the GPU.
* Restored the 7 videos (18 NAS files and 10 copies on the product pages) from the backup folder, and checked each one against the original's SHA256.
* Bumped the `?v=` cache parameter on the pages and refreshed the Jellyfin library so nobody kept seeing the cached 4K versions.
* Kept the 4 good videos and wrote a table of every file, its engine, and why it was kept or rolled back.

## What I took from it

* I changed stage 2 to save time and did not re-run the quality check before letting the batch replace live files. The faster model was the one that broke text. Any change to the pipeline should go back through the same check, starting with frames that have small text.
* Watching a video at normal size is not a quality check. Pulling exact frames at 1:1 found every problem in a few hours.
* Keeping untouched originals plus their hashes made the rollback boring, which is what a rollback should be.
* A web video also has a size budget. The rolled back files were 15 to 26 times bigger than the originals, which is not an improvement for a product page.
