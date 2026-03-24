package handler

import (
	"net/http"

	"github.com/gin-gonic/gin"
	"github.com/ecommerce/payment-service/internal/service"
)

type PaymentHandler struct {
	paymentService service.PaymentServiceInterface
}

func NewPaymentHandler(paymentSvc service.PaymentServiceInterface) *PaymentHandler {
	return &PaymentHandler{paymentService: paymentSvc}
}

type CreateIntentRequest struct {
	OrderID     string `json:"order_id" binding:"required"`
	Amount      int64  `json:"amount" binding:"required,min=1"`
	Currency    string `json:"currency" binding:"required"`
	Description string `json:"description"`
}

type ConfirmRequest struct {
	PaymentID string `json:"payment_id" binding:"required"`
}

type RefundRequest struct {
	PaymentID string `json:"payment_id" binding:"required"`
	Amount    int64  `json:"amount"` // 0 = full refund
}

func (h *PaymentHandler) CreatePaymentIntent(c *gin.Context) {
	var req CreateIntentRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	userID := c.GetHeader("X-User-ID")
	idempotencyKey := c.GetHeader("X-Idempotency-Key")

	payment, err := h.paymentService.CreatePaymentIntent(c.Request.Context(), service.CreateIntentInput{
		OrderID:        req.OrderID,
		UserID:         userID,
		Amount:         req.Amount,
		Currency:       req.Currency,
		Description:    req.Description,
		IdempotencyKey: idempotencyKey,
	})
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusCreated, payment)
}

func (h *PaymentHandler) ConfirmPayment(c *gin.Context) {
	var req ConfirmRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	payment, err := h.paymentService.ConfirmPayment(c.Request.Context(), req.PaymentID)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, payment)
}

func (h *PaymentHandler) RefundPayment(c *gin.Context) {
	var req RefundRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	payment, err := h.paymentService.RefundPayment(c.Request.Context(), req.PaymentID, req.Amount)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": err.Error()})
		return
	}

	c.JSON(http.StatusOK, payment)
}

func (h *PaymentHandler) GetPayment(c *gin.Context) {
	id := c.Param("id")
	payment, err := h.paymentService.GetPayment(c.Request.Context(), id)
	if err != nil {
		c.JSON(http.StatusNotFound, gin.H{"error": "Payment not found"})
		return
	}
	c.JSON(http.StatusOK, payment)
}

func (h *PaymentHandler) GetPaymentByOrder(c *gin.Context) {
	orderID := c.Param("orderId")
	payment, err := h.paymentService.GetPaymentByOrder(c.Request.Context(), orderID)
	if err != nil {
		c.JSON(http.StatusNotFound, gin.H{"error": "Payment not found for order"})
		return
	}
	c.JSON(http.StatusOK, payment)
}

func (h *PaymentHandler) HandleStripeWebhook(c *gin.Context) {
	// In production, verify the Stripe webhook signature
	var payload map[string]interface{}
	if err := c.ShouldBindJSON(&payload); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
		return
	}

	eventType, _ := payload["type"].(string)
	switch eventType {
	case "payment_intent.succeeded":
		// Handle succeeded payment
	case "payment_intent.payment_failed":
		// Handle failed payment
	case "refund.created":
		// Handle refund
	}

	c.JSON(http.StatusOK, gin.H{"received": true})
}
