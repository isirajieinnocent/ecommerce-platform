const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');
const { authMiddleware } = require('../middleware/auth');
const { generalLimiter, authLimiter, paymentLimiter, searchLimiter } = require('../middleware/rateLimit');
const { logger } = require('../middleware/logger');

const router = express.Router();

const SERVICE_URLS = {
  auth:           process.env.AUTH_SERVICE_URL           || 'http://auth-service:8001',
  user:           process.env.USER_SERVICE_URL           || 'http://user-service:8002',
  product:        process.env.PRODUCT_SERVICE_URL        || 'http://product-service:8003',
  inventory:      process.env.INVENTORY_SERVICE_URL      || 'http://inventory-service:8004',
  cart:           process.env.CART_SERVICE_URL           || 'http://cart-service:3001',
  order:          process.env.ORDER_SERVICE_URL          || 'http://order-service:8005',
  payment:        process.env.PAYMENT_SERVICE_URL        || 'http://payment-service:8006',
  notification:   process.env.NOTIFICATION_SERVICE_URL   || 'http://notification-service:8007',
  search:         process.env.SEARCH_SERVICE_URL         || 'http://search-service:8008',
  review:         process.env.REVIEW_SERVICE_URL         || 'http://review-service:8009',
  recommendation: process.env.RECOMMENDATION_SERVICE_URL || 'http://recommendation-service:8010',
  admin:          process.env.ADMIN_SERVICE_URL          || 'http://admin-service:3002',
};

const proxyOptions = (target, pathRewrite) => ({
  target,
  changeOrigin: true,
  pathRewrite,
  on: {
    error: (err, req, res) => {
      logger.error(`Proxy error to ${target}: ${err.message}`);
      res.status(502).json({ error: 'Service temporarily unavailable', service: target });
    },
    proxyReq: (proxyReq, req) => {
      proxyReq.setHeader('X-Request-ID', req.requestId || '');
      proxyReq.setHeader('X-Forwarded-For', req.ip || '');
      proxyReq.setHeader('X-Gateway-Version', '1.0.0');
    },
    proxyRes: (proxyRes, req, res) => {
      res.setHeader('X-Served-By', target);
    }
  },
  timeout: 30000,
  proxyTimeout: 30000,
});

// Apply global rate limiting
router.use(generalLimiter);

// Apply auth middleware globally
router.use(authMiddleware);

// Auth routes (stricter rate limit, no auth required)
router.use('/auth',
  authLimiter,
  createProxyMiddleware(proxyOptions(SERVICE_URLS.auth, { '^/api/auth': '' }))
);

// User routes
router.use('/users',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.user, { '^/api/users': '' }))
);

// Product routes (GET is public, write operations need auth)
router.use('/products',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.product, { '^/api/products': '' }))
);

// Inventory routes
router.use('/inventory',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.inventory, { '^/api/inventory': '' }))
);

// Cart routes
router.use('/cart',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.cart, { '^/api/cart': '' }))
);

// Order routes
router.use('/orders',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.order, { '^/api/orders': '' }))
);

// Payment routes (stricter rate limiting)
router.use('/payments',
  paymentLimiter,
  createProxyMiddleware(proxyOptions(SERVICE_URLS.payment, { '^/api/payments': '' }))
);

// Notification routes
router.use('/notifications',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.notification, { '^/api/notifications': '' }))
);

// Search routes (separate rate limit)
router.use('/search',
  searchLimiter,
  createProxyMiddleware(proxyOptions(SERVICE_URLS.search, { '^/api/search': '' }))
);

// Review routes
router.use('/reviews',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.review, { '^/api/reviews': '' }))
);

// Recommendation routes
router.use('/recommendations',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.recommendation, { '^/api/recommendations': '' }))
);

// Admin routes
router.use('/admin',
  createProxyMiddleware(proxyOptions(SERVICE_URLS.admin, { '^/api/admin': '' }))
);

module.exports = router;
