package service

import (
	"context"
	"encoding/json"
	"fmt"
	"time"

	"github.com/google/uuid"
	"github.com/ecommerce/payment-service/internal/model"
	"github.com/ecommerce/payment-service/internal/repository"
	stripeClient "github.com/ecommerce/payment-service/internal/stripe"
)

type PaymentServiceInterface interface {
	CreatePaymentIntent(ctx context.Context, input CreateIntentInput) (*model.Payment, error)
	ConfirmPayment(ctx context.Context, paymentID string) (*model.Payment, error)
	RefundPayment(ctx context.Context, paymentID string, amount int64) (*model.Payment, error)
	GetPayment(ctx context.Context, id string) (*model.Payment, error)
	GetPaymentByOrder(ctx context.Context, orderID string) (*model.Payment, error)
}

type CreateIntentInput struct {
	OrderID         string
	UserID          string
	Amount          int64
	Currency        string
	Description     string
	IdempotencyKey  string
}

type paymentService struct {
	repo            repository.PaymentRepository
	idempotencyRepo repository.IdempotencyRepository
	stripe          *stripeClient.Client
}

func NewPaymentService(repo repository.PaymentRepository, idempotencyRepo repository.IdempotencyRepository, stripe *stripeClient.Client) PaymentServiceInterface {
	return &paymentService{repo: repo, idempotencyRepo: idempotencyRepo, stripe: stripe}
}

func (s *paymentService) CreatePaymentIntent(ctx context.Context, input CreateIntentInput) (*model.Payment, error) {
	// Idempotency check
	if input.IdempotencyKey != "" {
		cached, err := s.idempotencyRepo.Get(ctx, input.IdempotencyKey)
		if err == nil && cached != "" {
			var payment model.Payment
			if err := json.Unmarshal([]byte(cached), &payment); err == nil {
				return &payment, nil
			}
		}
	}

	// Create Stripe payment intent
	result, err := s.stripe.CreatePaymentIntent(stripeClient.CreateIntentParams{
		Amount:      input.Amount,
		Currency:    input.Currency,
		OrderID:     input.OrderID,
		UserID:      input.UserID,
		Description: input.Description,
	})
	if err != nil {
		return nil, fmt.Errorf("stripe error: %w", err)
	}

	payment := &model.Payment{
		ID:              uuid.New().String(),
		OrderID:         input.OrderID,
		UserID:          input.UserID,
		Amount:          input.Amount,
		Currency:        input.Currency,
		Status:          model.StatusPending,
		StripePaymentID: result.ID,
		ClientSecret:    result.ClientSecret,
		CreatedAt:       time.Now(),
		UpdatedAt:       time.Now(),
	}

	if err := s.repo.Create(ctx, payment); err != nil {
		return nil, fmt.Errorf("creating payment record: %w", err)
	}

	// Cache for idempotency
	if input.IdempotencyKey != "" {
		paymentJSON, _ := json.Marshal(payment)
		_ = s.idempotencyRepo.Set(ctx, input.IdempotencyKey, string(paymentJSON), 24*time.Hour)
	}

	return payment, nil
}

func (s *paymentService) ConfirmPayment(ctx context.Context, paymentID string) (*model.Payment, error) {
	payment, err := s.repo.FindByID(ctx, paymentID)
	if err != nil {
		return nil, fmt.Errorf("payment not found: %w", err)
	}

	result, err := s.stripe.ConfirmPaymentIntent(payment.StripePaymentID)
	if err != nil {
		_ = s.repo.UpdateStatus(ctx, payment.ID, model.StatusFailed, err.Error())
		return nil, fmt.Errorf("stripe confirmation error: %w", err)
	}

	status := model.StatusSucceeded
	if result.Status != "succeeded" {
		status = model.StatusFailed
	}

	_ = s.repo.UpdateStatus(ctx, payment.ID, status, "")

	payment.Status = status
	return payment, nil
}

func (s *paymentService) RefundPayment(ctx context.Context, paymentID string, amount int64) (*model.Payment, error) {
	payment, err := s.repo.FindByID(ctx, paymentID)
	if err != nil {
		return nil, fmt.Errorf("payment not found: %w", err)
	}

	if payment.Status != model.StatusSucceeded {
		return nil, fmt.Errorf("cannot refund payment with status: %s", payment.Status)
	}

	result, err := s.stripe.RefundPayment(payment.StripePaymentID, amount)
	if err != nil {
		return nil, fmt.Errorf("stripe refund error: %w", err)
	}

	_ = s.repo.UpdateRefundID(ctx, payment.ID, result.ID)
	payment.RefundID = result.ID
	payment.Status = model.StatusRefunded
	return payment, nil
}

func (s *paymentService) GetPayment(ctx context.Context, id string) (*model.Payment, error) {
	return s.repo.FindByID(ctx, id)
}

func (s *paymentService) GetPaymentByOrder(ctx context.Context, orderID string) (*model.Payment, error) {
	return s.repo.FindByOrderID(ctx, orderID)
}
