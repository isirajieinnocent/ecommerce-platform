package service

import (
	"context"
	"errors"
	"time"

	"github.com/google/uuid"
	"github.com/ecommerce/user-service/internal/model"
	"github.com/ecommerce/user-service/internal/repository"
)

var ErrUserNotFound = errors.New("user not found")

type UserServiceInterface interface {
	GetByID(ctx context.Context, id string) (*model.UserProfile, error)
	Update(ctx context.Context, id string, input UpdateUserInput) (*model.UserProfile, error)
	List(ctx context.Context, page, limit int) ([]*model.UserProfile, int64, error)
	GetAddresses(ctx context.Context, userID string) ([]*model.Address, error)
	CreateAddress(ctx context.Context, userID string, input CreateAddressInput) (*model.Address, error)
	UpdateAddress(ctx context.Context, userID, addressID string, input CreateAddressInput) (*model.Address, error)
	DeleteAddress(ctx context.Context, userID, addressID string) error
}

type UpdateUserInput struct {
	FirstName   string
	LastName    string
	PhoneNumber string
	AvatarURL   string
}

type CreateAddressInput struct {
	Label      string
	Street     string
	City       string
	State      string
	Country    string
	PostalCode string
	IsDefault  bool
}

type userService struct {
	repo repository.UserRepository
}

func NewUserService(repo repository.UserRepository) UserServiceInterface {
	return &userService{repo: repo}
}

func (s *userService) GetByID(ctx context.Context, id string) (*model.UserProfile, error) {
	return s.repo.FindByID(ctx, id)
}

func (s *userService) Update(ctx context.Context, id string, input UpdateUserInput) (*model.UserProfile, error) {
	profile, err := s.repo.FindByID(ctx, id)
	if err != nil {
		return nil, ErrUserNotFound
	}

	if input.FirstName != "" {
		profile.FirstName = input.FirstName
	}
	if input.LastName != "" {
		profile.LastName = input.LastName
	}
	if input.PhoneNumber != "" {
		profile.PhoneNumber = input.PhoneNumber
	}
	if input.AvatarURL != "" {
		profile.AvatarURL = input.AvatarURL
	}
	profile.UpdatedAt = time.Now()

	if err := s.repo.Update(ctx, profile); err != nil {
		return nil, err
	}
	return profile, nil
}

func (s *userService) List(ctx context.Context, page, limit int) ([]*model.UserProfile, int64, error) {
	offset := (page - 1) * limit
	return s.repo.List(ctx, offset, limit)
}

func (s *userService) GetAddresses(ctx context.Context, userID string) ([]*model.Address, error) {
	return s.repo.FindAddressesByUserID(ctx, userID)
}

func (s *userService) CreateAddress(ctx context.Context, userID string, input CreateAddressInput) (*model.Address, error) {
	if input.IsDefault {
		_ = s.repo.UnsetDefaultAddress(ctx, userID)
	}

	address := &model.Address{
		ID:         uuid.New().String(),
		UserID:     userID,
		Label:      input.Label,
		Street:     input.Street,
		City:       input.City,
		State:      input.State,
		Country:    input.Country,
		PostalCode: input.PostalCode,
		IsDefault:  input.IsDefault,
		CreatedAt:  time.Now(),
		UpdatedAt:  time.Now(),
	}

	if err := s.repo.CreateAddress(ctx, address); err != nil {
		return nil, err
	}
	return address, nil
}

func (s *userService) UpdateAddress(ctx context.Context, userID, addressID string, input CreateAddressInput) (*model.Address, error) {
	if input.IsDefault {
		_ = s.repo.UnsetDefaultAddress(ctx, userID)
	}

	address := &model.Address{
		ID:         addressID,
		UserID:     userID,
		Label:      input.Label,
		Street:     input.Street,
		City:       input.City,
		State:      input.State,
		Country:    input.Country,
		PostalCode: input.PostalCode,
		IsDefault:  input.IsDefault,
		UpdatedAt:  time.Now(),
	}

	if err := s.repo.UpdateAddress(ctx, address); err != nil {
		return nil, err
	}
	return address, nil
}

func (s *userService) DeleteAddress(ctx context.Context, userID, addressID string) error {
	return s.repo.DeleteAddress(ctx, userID, addressID)
}
