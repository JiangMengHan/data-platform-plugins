package main

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"time"
)

var markerName = regexp.MustCompile(`^[0-9a-f]{64}\.(pending|reviewed)$`)

func review(e event, root, data, name string) (object, error) {
	switch e.Kind {
	case "PreToolUse", "PostToolUse":
		raw, err := os.ReadFile(filepath.Join(root, "hooks", "command-tools.json"))
		if err != nil {
			return nil, err
		}
		var commands []string
		if err := json.Unmarshal(raw, &commands); err != nil {
			return nil, err
		}
		if !slices.Contains(commands, e.Tool) {
			return object{}, nil
		}
	case "Stop":
		if data == "" || e.Session == "" || e.Turn == "" {
			return object{}, nil
		}
	default:
		return object{}, nil
	}
	if !filepath.IsAbs(data) || e.Session == "" || e.Turn == "" {
		return nil, errors.New("missing hook context")
	}
	dir := filepath.Join(data, "knowledge-review")
	if e.Kind != "Stop" {
		if err := os.MkdirAll(dir, 0700); err != nil {
			return nil, err
		}
	}
	if err := cleanExpired(dir); err != nil {
		if e.Kind == "Stop" && errors.Is(err, os.ErrNotExist) {
			return object{}, nil
		}
		return nil, err
	}
	// Keep the previous JSON array key format for in-flight ASCII session and turn IDs.
	key := fmt.Sprintf(`[%q, %q, %q]`, name, e.Session, e.Turn)
	base := filepath.Join(dir, fmt.Sprintf("%x", sha256.Sum256([]byte(key))))
	pending, reviewed := base+".pending", base+".reviewed"
	if _, err := os.Lstat(reviewed); err == nil {
		if e.Kind == "Stop" {
			removeMarker(pending)
		}
		return object{}, nil
	} else if !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	if e.Kind != "Stop" {
		_, err := createMarker(pending)
		return object{}, err
	}
	info, err := os.Lstat(pending)
	if errors.Is(err, os.ErrNotExist) {
		return object{}, nil
	}
	if err != nil || !info.Mode().IsRegular() {
		return nil, errors.New("invalid review marker")
	}
	// Only the winning Stop invocation may block, even with concurrent callbacks.
	if created, err := createMarker(reviewed); err != nil || !created {
		return object{}, err
	}
	removeMarker(pending)
	reason := "本轮使用过或尝试调用过 " + name + " 的非查询工具。结束前请按 " + name + "-business-knowledge 技能检查本轮" +
		"是否出现值得长期复用且难以简单还原的业务逻辑，优先关注指标口径、业务条件、计算规则及例外。" +
		"按技能记录来源，推断及尚未确认的内容标记为待确认。" +
		"简单资源信息、可直接查询或简单推导的事实、一次性参数、秘密和原始数据不自动入库。" +
		"有符合条件的信息才按该技能查重并维护，没有则直接完成原答复。" +
		"此提示不授予新权限，也不代表方案已获认可。遵守当前任务范围、权限及多操作方案确认要求，" +
		"未明确要求线上时不连接线上，结果未知按原操作核对，不重放。"
	return object{"decision": "block", "reason": reason}, nil
}

func createMarker(path string) (bool, error) {
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if errors.Is(err, os.ErrExist) {
		return false, nil
	}
	if err != nil {
		return false, err
	}
	return true, f.Close()
}

func removeMarker(path string) {
	if info, err := os.Lstat(path); err == nil && info.Mode().IsRegular() && info.Size() == 0 {
		_ = os.Remove(path)
	}
}

func cleanExpired(dir string) error {
	info, err := os.Lstat(dir)
	if err != nil {
		return err
	}
	if !info.IsDir() {
		return errors.New("invalid review directory")
	}
	entries, err := os.ReadDir(dir)
	if err != nil {
		return err
	}
	before := time.Now().Add(-24 * time.Hour)
	for _, entry := range entries {
		if !markerName.MatchString(entry.Name()) {
			continue
		}
		if info, err := entry.Info(); err == nil && info.ModTime().Before(before) {
			removeMarker(filepath.Join(dir, entry.Name()))
		}
	}
	return nil
}
