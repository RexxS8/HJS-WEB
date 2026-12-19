/**
 * Heri Jaya Sun (HJS) - Outbound Click Tracking for GA4, Meta Pixel, and TikTok Pixel.
 * Triggers client-side analytics events cleanly whenever a tracked outbound link is clicked.
 */
(function () {
  "use strict";

  function fireMarketingPixels(el) {
    const platform = el.dataset.trackPlatform || "unknown";
    const productId = el.dataset.trackProductId || "";
    const productName = el.dataset.trackProductName || "";
    const productPrice = Number(el.dataset.trackProductPrice || 0);
    const isWhatsApp = platform === "whatsapp";
    const isSocial = platform === "instagram" || platform === "tiktok_social";

    // 1. Google Analytics 4 (GA4)
    if (typeof window.gtag === "function") {
      if (productId) {
        window.gtag("event", "select_item", {
          item_list_name: "HJS Catalog Outbound",
          platform: platform,
          currency: "IDR",
          value: productPrice,
          items: [
            {
              item_id: productId,
              item_name: productName,
              price: productPrice,
            },
          ],
        });
      }
      window.gtag("event", "outbound_click", {
        event_category: isSocial ? "social" : isWhatsApp ? "whatsapp" : "marketplace",
        event_label: productName ? `${platform}:${productName}` : `store:${platform}`,
        platform: platform,
        value: productPrice || 0,
      });
    }

    // 2. Meta Pixel (Facebook / Instagram Ads)
    if (typeof window.fbq === "function") {
      const fbEvent = isWhatsApp ? "Contact" : isSocial ? "ViewContent" : "InitiateCheckout";
      const fbPayload = {
        content_category: platform,
        currency: "IDR",
      };
      if (productId) {
        fbPayload.content_ids = [productId];
        fbPayload.content_name = productName;
        fbPayload.content_type = "product";
        fbPayload.value = productPrice;
      }
      window.fbq("track", fbEvent, fbPayload);
    }

    // 3. TikTok Pixel
    if (window.ttq && typeof window.ttq.track === "function") {
      const ttEvent = isWhatsApp ? "Contact" : isSocial ? "ClickButton" : "InitiateCheckout";
      const ttPayload = {
        description: platform,
        currency: "IDR",
      };
      if (productId) {
        ttPayload.content_id = productId;
        ttPayload.content_name = productName;
        ttPayload.value = productPrice;
      }
      window.ttq.track(ttEvent, ttPayload);
    }
  }

  document.addEventListener("click", function (event) {
    const link = event.target.closest("a[data-track-platform]");
    if (!link) return;
    try {
      fireMarketingPixels(link);
    } catch (err) {
      // Never block user navigation if third-party tracking scripts fail.
      console.warn("HJS tracking hook error:", err);
    }
  });
})();
