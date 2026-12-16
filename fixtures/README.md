# Fixtures

Everything in this folder is a placeholder: flat colored tiles labeled PLACEHOLDER, built by `tests/make_fixtures.py`. They let the structural tests run. They are not Larry's images and prove nothing about how the pipeline treats real creative.

| Folder | Stands in for |
| --- | --- |
| `swipe/` | Larry's swipe file (20 images) |
| `product/` | Grip Guard product photos |
| `standin-renders/` | Generated images, for testing how images link to prompts |
| `swipe-b/`, `product-b/` | A second product, for the reuse test (T13) |

## Larry's real files go here

```
fixtures/larry/swipe/      his ~20 reference images
fixtures/larry/product/    Grip Guard product photos
fixtures/larry/golden/right/   10 renders with the product right
fixtures/larry/golden/wrong/   10 renders with the product wrong
```

Once these exist, the blocked tests for T3, T4, T7, T8 and T11 can be run for real.
