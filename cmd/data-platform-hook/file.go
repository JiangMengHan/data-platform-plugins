package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"unicode/utf8"
)

func deny(reason string) object {
	return object{"hookSpecificOutput": object{
		"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason,
	}}
}

func expandFile(e event) object {
	if e.Kind != "PreToolUse" {
		return object{}
	}
	var parentKey string
	switch e.Tool {
	case "data_etl_task_create":
		parentKey = "config"
	case "data_etl_task_patch":
		parentKey = "patch"
	case "workspace_node_create", "workspace_node_save":
	default:
		return object{}
	}
	input, err := decodeInput(e.Input)
	if err != nil || input == nil {
		return deny("工具参数不是对象，无法展开本地文件")
	}
	parent := input
	source, target, label, limit := "contentFile", "content", "工作空间文件", 10<<20
	if parentKey != "" {
		parent, _ = input[parentKey].(object)
		if parent == nil {
			return deny("配置参数不是对象，无法展开本地文件")
		}
		source, target, label, limit = "transformConfigFile", "transformConfig", "ETL 映射", 512<<10
	}
	if parent[source] == nil {
		return object{}
	}
	path, ok := parent[source].(string)
	if !ok {
		return deny(source + " 必须是字符串")
	}
	if _, exists := parent[target]; exists {
		return deny(source + " 与 " + target + " 不能同时提供")
	}
	if parentKey != "" && input["confirmed"] != true {
		return deny("展开本地文件前必须已获得操作确认并传 confirmed:true")
	}
	if parent["kind"] == "directory" {
		return deny("目录不能使用 contentFile")
	}
	path = strings.TrimSpace(path)
	content, err := readText(e.CWD, path, limit)
	if err != nil {
		return deny("本地" + label + "未展开，" + err.Error())
	}
	if parentKey != "" && content == "" {
		return deny("ETL 映射文件不能为空")
	}
	parent[target] = content
	delete(parent, source)
	if parentKey == "" {
		// Include the minimal tools/call envelope and escaping, as in the actual output.
		request := object{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": object{"name": e.Tool, "arguments": input}}
		var buf bytes.Buffer
		enc := json.NewEncoder(&buf)
		enc.SetEscapeHTML(false)
		if enc.Encode(request) != nil || buf.Len()-1 > 16<<20 {
			return deny("文本展开后的 JSON 请求超过默认上限 16 MiB。请核对大小，必要时使用现有 Base64 文件入口。")
		}
	}
	return object{"hookSpecificOutput": object{
		"hookEventName": "PreToolUse", "permissionDecision": "allow",
		"permissionDecisionReason": fmt.Sprintf("已从工作区文件 %s 展开%s（%d 字节）", filepath.ToSlash(filepath.Clean(path)), label, len(content)),
		"updatedInput":             input,
	}}
}

// Only fixed diagnostics may leave this function. A PathError would expose local paths.
func readText(cwd, path string, limit int) (string, error) {
	if !filepath.IsAbs(cwd) || !filepath.IsLocal(path) || strings.ContainsAny(path, "\x00\n\r") {
		return "", errors.New("只接受当前工作区内的相对文件路径")
	}
	root, err := os.OpenRoot(cwd)
	if err != nil {
		return "", errors.New("无法打开当前工作区")
	}
	defer root.Close()
	// Root confines the open even during a rename. Additionally forbid links whose
	// destinations are inside the root, including links in parent components.
	var before os.FileInfo
	var rel string
	for part := range strings.SplitSeq(filepath.ToSlash(path), "/") {
		if before != nil && !before.IsDir() {
			return "", errors.New("父路径必须是目录")
		}
		if part == "" || part == "." {
			continue
		}
		rel = filepath.Join(rel, part)
		before, err = root.Lstat(rel)
		if err != nil {
			return "", errors.New("文件不存在或无法访问")
		}
		if before.Mode()&os.ModeSymlink != 0 || (!before.IsDir() && !before.Mode().IsRegular()) {
			return "", errors.New("不允许符号链接或特殊文件")
		}
	}
	if before == nil || !before.Mode().IsRegular() {
		return "", errors.New("只允许普通文件")
	}
	f, err := root.Open(rel)
	if err != nil {
		return "", errors.New("无法安全打开文件")
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || !os.SameFile(before, info) {
		return "", errors.New("文件类型或位置发生变化")
	}
	if info.Size() > int64(limit) {
		return "", fmt.Errorf("文件超过 %d 字节", limit)
	}
	raw, err := io.ReadAll(io.LimitReader(f, int64(limit)+1))
	if err != nil {
		return "", errors.New("无法读取文件")
	}
	if len(raw) > limit {
		return "", fmt.Errorf("文件超过 %d 字节", limit)
	}
	if !utf8.Valid(raw) || bytes.IndexByte(raw, 0) >= 0 {
		return "", errors.New("文件必须是没有 NUL 字节的有效 UTF-8 文本")
	}
	return string(raw), nil
}
