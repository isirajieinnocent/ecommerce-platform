const jwt = require('jsonwebtoken');
const { logger } = require('./logger');

const JWT_SECRET = process.env.JWT_SECRET || 'your-secret-key-change-in-production';

// Routes that don't require authentication
const PUBLIC_ROUTES = [
  { path: '/api/auth/login', method: 'POST' },
  { path: '/api/auth/register', method: 'POST' },
  { path: '/api/auth/refresh', method: 'POST' },
  { path: '/api/products', method: 'GET' },
  { path: '/api/search', method: 'GET' },
  { path: '/health', method: 'GET' },
  { path: '/ready', method: 'GET' },
];

const isPublicRoute = (path, method) => {
  return PUBLIC_ROUTES.some(route => {
    const pathMatch = path.startsWith(route.path);
    const methodMatch = route.method === method || route.method === 'ANY';
    return pathMatch && methodMatch;
  });
};

const authMiddleware = (req, res, next) => {
  if (isPublicRoute(req.path, req.method)) {
    return next();
  }

  const authHeader = req.headers['authorization'];
  if (!authHeader) {
    return res.status(401).json({ error: 'Authorization header missing' });
  }

  const parts = authHeader.split(' ');
  if (parts.length !== 2 || parts[0] !== 'Bearer') {
    return res.status(401).json({ error: 'Invalid authorization format. Expected: Bearer <token>' });
  }

  const token = parts[1];

  try {
    const decoded = jwt.verify(token, JWT_SECRET, {
      algorithms: ['HS256'],
      issuer: process.env.JWT_ISSUER || 'ecommerce-auth-service',
    });

    // Attach user info to request headers for downstream services
    req.headers['x-user-id'] = decoded.sub || decoded.userId;
    req.headers['x-user-email'] = decoded.email;
    req.headers['x-user-roles'] = JSON.stringify(decoded.roles || []);
    req.headers['x-user-tenant'] = decoded.tenant || 'default';

    // Remove raw auth header to prevent token leaking to downstream
    delete req.headers['authorization'];
    // Re-add sanitized version for services that need it
    req.headers['x-authenticated'] = 'true';

    logger.debug(`Auth: user ${decoded.sub} authorized for ${req.method} ${req.path}`);
    next();
  } catch (err) {
    if (err.name === 'TokenExpiredError') {
      return res.status(401).json({ error: 'Token expired', code: 'TOKEN_EXPIRED' });
    }
    if (err.name === 'JsonWebTokenError') {
      return res.status(401).json({ error: 'Invalid token', code: 'INVALID_TOKEN' });
    }
    logger.error(`JWT verification error: ${err.message}`);
    return res.status(401).json({ error: 'Authentication failed' });
  }
};

// Role-based access control middleware factory
const requireRole = (...roles) => (req, res, next) => {
  const userRoles = JSON.parse(req.headers['x-user-roles'] || '[]');
  const hasRole = roles.some(role => userRoles.includes(role));
  if (!hasRole) {
    return res.status(403).json({
      error: 'Insufficient permissions',
      required: roles,
      actual: userRoles
    });
  }
  next();
};

module.exports = { authMiddleware, requireRole };
