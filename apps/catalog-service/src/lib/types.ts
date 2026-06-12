import { z } from 'zod';

export const InstagramRawPostSchema = z.object({
  id: z.string().min(1),
  caption: z.string().optional(),
  media_type: z.string().min(1),
  media_url: z.string().min(1),
  children: z
    .object({
      data: z.array(
        z.object({
          id: z.string().optional(),
          media_type: z.string().min(1),
          media_url: z.string().min(1),
        }),
      ),
    })
    .optional(),
});

export const RawPostsSchema = z.array(InstagramRawPostSchema);

export const NormalizedPostSchema = z.object({
  postId: z.string().min(1),
  caption: z.string(),
  imagePaths: z.array(z.string().url()).min(1),
});

export const NormalizedPostsSchema = z.array(NormalizedPostSchema);

export const ImageSimilaritySearchQuerySchema = z.object({
  imageId: z.string().min(1),
  limit: z.number().int().positive().max(100).default(10),
});

export type RawPost = z.infer<typeof InstagramRawPostSchema>;
export type NormalizedPost = z.infer<typeof NormalizedPostSchema>;
export type ImageSimilaritySearchQuery = z.infer<
  typeof ImageSimilaritySearchQuerySchema
>;
