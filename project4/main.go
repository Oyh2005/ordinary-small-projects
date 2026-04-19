package main

import (
	"context"
	"encoding/json"
	"log"
	"net/http"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"
)

// ==================== 1. 全局配置 & 常量 ====================
const (
	addr        = ":8888"
	readTimeout = 5 * time.Second
)

// ==================== 2. 自定义错误 ====================
type AppError struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
}

func (e *AppError) Error() string {
	return e.Message
}

// ==================== 3. 数据模型 ====================
type User struct {
	ID   string `json:"id"`
	Name string `json:"name"`
	Age  int    `json:"age"`
}

// ==================== 4. 存储层（模拟数据库） ====================
type UserStore interface {
	Save(user *User) *AppError
	GetByID(id string) (*User, *AppError)
	List() ([]*User, *AppError)
}

type MemoryStore struct {
	mu    sync.RWMutex
	users map[string]*User
}

func NewMemoryStore() *MemoryStore {
	return &MemoryStore{
		users: make(map[string]*User),
	}
}

func (s *MemoryStore) Save(user *User) *AppError {
	if user.ID == "" || user.Name == "" {
		return &AppError{Code: 400, Message: "ID 和 Name 不能为空"}
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	s.users[user.ID] = user
	return nil
}

func (s *MemoryStore) GetByID(id string) (*User, *AppError) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	user, exists := s.users[id]
	if !exists {
		return nil, &AppError{Code: 404, Message: "用户不存在"}
	}
	return user, nil
}

func (s *MemoryStore) List() ([]*User, *AppError) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	list := make([]*User, 0, len(s.users))
	for _, u := range s.users {
		list = append(list, u)
	}
	return list, nil
}

// ==================== 5. 服务层（业务逻辑） ====================
type UserService struct {
	store UserStore
}

func NewUserService(store UserStore) *UserService {
	return &UserService{store: store}
}

// 并发初始化测试数据
func (s *UserService) InitDemoData() {
	var wg sync.WaitGroup
	demoUsers := []*User{
		{ID: "1", Name: "张三", Age: 20},
		{ID: "2", Name: "李四", Age: 25},
		{ID: "3", Name: "王五", Age: 30},
	}

	wg.Add(len(demoUsers))
	for _, u := range demoUsers {
		go func(user *User) {
			defer wg.Done()
			_ = s.store.Save(user)
		}(u)
	}
	wg.Wait()
}

// ==================== 6. 处理器（HTTP 接口） ====================
type UserHandler struct {
	service *UserService
}

func NewUserHandler(service *UserService) *UserHandler {
	return &UserHandler{service: service}
}

// 统一响应格式
func response(w http.ResponseWriter, data interface{}, err *AppError) {
	w.Header().Set("Content-Type", "application/json")
	if err != nil {
		w.WriteHeader(err.Code)
		_ = json.NewEncoder(w).Encode(err)
		return
	}
	_ = json.NewEncoder(w).Encode(data)
}

// 获取用户列表
func (h *UserHandler) ListUsers(w http.ResponseWriter, r *http.Request) {
	users, err := h.service.store.List()
	response(w, users, err)
}

// 获取单个用户
func (h *UserHandler) GetUser(w http.ResponseWriter, r *http.Request) {
	id := r.URL.Query().Get("id")
	user, err := h.service.store.GetByID(id)
	response(w, user, err)
}

// 创建用户
func (h *UserHandler) CreateUser(w http.ResponseWriter, r *http.Request) {
	var user User
	if err := json.NewDecoder(r.Body).Decode(&user); err != nil {
		response(w, nil, &AppError{400, "参数格式错误"})
		return
	}
	appErr := h.service.store.Save(&user)
	response(w, map[string]string{"status": "ok"}, appErr)
}

// ==================== 7. 中间件 ====================
// 日志中间件
func loggingMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		log.Printf("开始请求: %s %s", r.Method, r.URL.Path)
		next.ServeHTTP(w, r)
		log.Printf("结束请求: %s %s, 耗时: %v", r.Method, r.URL.Path, time.Since(start))
	})
}

// ==================== 8. 路由 ====================
func newRouter(handler *UserHandler) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /users", handler.ListUsers)
	mux.HandleFunc("GET /user", handler.GetUser)
	mux.HandleFunc("POST /user/create", handler.CreateUser)
	return loggingMiddleware(mux)
}

// ==================== 9. 主函数 & 优雅关闭 ====================
func main() {
	// 1. 初始化依赖
	store := NewMemoryStore()
	service := NewUserService(store)
	service.InitDemoData() // 并发初始化测试数据
	handler := NewUserHandler(service)
	router := newRouter(handler)

	// 2. 创建 HTTP 服务
	server := &http.Server{
		Addr:         addr,
		Handler:      router,
		ReadTimeout:  readTimeout,
		WriteTimeout: readTimeout,
	}

	// 3. 启动服务（协程）
	go func() {
		log.Println("服务启动成功：http://localhost" + addr)
		if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("启动失败：%v\n", err)
		}
	}()

	// 4. 优雅关闭（监听系统信号）
	quit := make(chan os.Signal, 1)
	signal.Notify(quit, syscall.SIGINT, syscall.SIGTERM)
	<-quit
	log.Println("正在关闭服务...")

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := server.Shutdown(ctx); err != nil {
		log.Fatalf("强制关闭：%v", err)
	}

	log.Println("服务已安全退出")
}