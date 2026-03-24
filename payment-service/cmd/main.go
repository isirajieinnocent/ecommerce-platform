package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/gin-gonic/gin"
	"github.com/ecommerce/payment-service/internal/handler"
	"github.com/ecommerce/payment-service/internal/repository"
	"github.com/ecommerce/payment-service/internal/service"
	stripeClient "github.com/ecommerce/payment-service/internal/stripe"
)

func main() {
	db, err := repository.NewPostgresDB()
	if err != nil {
		log.Fatalf("Failed to connect to database: %v", err)
	}
	defer db.Close()

	if err := repository.RunMigrations(db); err != nil {
		log.Fatalf("Failed to run migrations: %v", err)
	}

	redisClient, err := repository.NewRedisClient()
	if err != nil {
		log.Fatalf("Failed to connect to Redis: %v", err)
	}
	defer redisClient.Close()

	stripeAPIKey := os.Getenv("STRIPE_SECRET_KEY")
	stripe := stripeClient.NewClient(stripeAPIKey)

	paymentRepo := repository.NewPaymentRepository(db)
	idempotencyRepo := repository.NewIdempotencyRepository(redisClient)
	paymentSvc := service.NewPaymentService(paymentRepo, idempotencyRepo, stripe)
	paymentHandler := handler.NewPaymentHandler(paymentSvc)

	if os.Getenv("GIN_MODE") == "release" {
		gin.SetMode(gin.ReleaseMode)
	}

	r := gin.New()
	r.Use(gin.Recovery())
	r.Use(corsMiddleware())

	r.GET("/health", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"status": "healthy", "service": "payment-service"})
	})

	v1 := r.Group("/v1/payments")
	{
		v1.POST("/intent", paymentHandler.CreatePaymentIntent)
		v1.POST("/confirm", paymentHandler.ConfirmPayment)
		v1.POST("/refund", paymentHandler.RefundPayment)
		v1.GET("/:id", paymentHandler.GetPayment)
		v1.GET("/order/:orderId", paymentHandler.GetPaymentByOrder)
		v1.POST("/webhook", paymentHandler.HandleStripeWebhook)
	}

	port := os.Getenv("PORT")
	if port == "" {
		port = "8006"
	}

	srv := &http.Server{
		Addr:         fmt.Sprintf("0.0.0.0:%s", port),
		Handler:      r,
		ReadTimeout:  30 * time.Second,
		WriteTimeout: 30 * time.Second,
	}

	go func() {
		log.Printf("Payment service starting on port %s", port)
		if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("Server error: %v", err)
		}
	}()

	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit

	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	srv.Shutdown(ctx)
}

func corsMiddleware() gin.HandlerFunc {
	return func(c *gin.Context) {
		c.Header("Access-Control-Allow-Origin", "*")
		c.Header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
		c.Header("Access-Control-Allow-Headers", "Origin, Content-Type, Authorization, X-Idempotency-Key")
		if c.Request.Method == "OPTIONS" {
			c.AbortWithStatus(http.StatusNoContent)
			return
		}
		c.Next()
	}
}
