package middleware

import (
	"net/http"

	"github.com/gin-gonic/gin"
)

func ExtractUserFromHeaders() gin.HandlerFunc {
	return func(c *gin.Context) {
		userID := c.GetHeader("X-User-ID")
		if userID == "" {
			c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "Unauthorized"})
			return
		}
		c.Set("x-user-id", userID)
		c.Set("x-user-email", c.GetHeader("X-User-Email"))
		c.Set("x-user-roles", c.GetHeader("X-User-Roles"))
		c.Next()
	}
}

func RequestLogger() gin.HandlerFunc {
	return gin.Logger()
}

func CORS() gin.HandlerFunc {
	return func(c *gin.Context) {
		c.Header("Access-Control-Allow-Origin", "*")
		c.Header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS, PATCH")
		c.Header("Access-Control-Allow-Headers", "Origin, Content-Type, Authorization, X-Request-ID, X-User-ID")
		if c.Request.Method == "OPTIONS" {
			c.AbortWithStatus(http.StatusNoContent)
			return
		}
		c.Next()
	}
}
