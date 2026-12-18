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

var markerName = regexp.MustCompile(`^([0-9a-f]{64}\.(pending|lineage|reviewed)|\.sweep-[0-9]{10})$`)

func listedTool(root, list, tool string) (bool, error) {
	raw, err := os.ReadFile(filepath.Join(root, "hooks", list))
	if err != nil {
		return false, err
	}
	var commands []string
	if err := json.Unmarshal(raw, &commands); err != nil {
		return false, err
	}
	return slices.Contains(commands, tool), nil
}

func review(e event, root, data, name string) (object, error) {
	switch e.Kind {
	case "PreToolUse", "PostToolUse":
		command, err := listedTool(root, "command-tools.json", e.Tool)
		if err != nil {
			return nil, err
		}
		if !command {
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
	if err := cleanExpired(dir, time.Now()); err != nil {
		if e.Kind == "Stop" && errors.Is(err, os.ErrNotExist) {
			return object{}, nil
		}
		return nil, err
	}
	// Keep the previous JSON array key format for in-flight ASCII session and turn IDs.
	key := fmt.Sprintf(`[%q, %q, %q]`, name, e.Session, e.Turn)
	base := filepath.Join(dir, fmt.Sprintf("%x", sha256.Sum256([]byte(key))))
	pending, lineage, reviewed := base+".pending", base+".lineage", base+".reviewed"
	if _, err := os.Lstat(reviewed); err == nil {
		if e.Kind == "Stop" {
			removeMarker(pending)
			removeMarker(lineage)
		}
		return object{}, nil
	} else if !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	if e.Kind != "Stop" {
		// Preserve knowledge review even if the optional classification is damaged.
		if _, err := createMarker(pending); err != nil {
			return nil, err
		}
		needsLineage, err := listedTool(root, "lineage-tools.json", e.Tool)
		if err == nil && needsLineage {
			_, err = createMarker(lineage)
		}
		return object{}, err
	}
	info, err := os.Lstat(pending)
	if errors.Is(err, os.ErrNotExist) {
		return object{}, nil
	}
	if err != nil || !info.Mode().IsRegular() || info.Size() != 0 {
		return nil, errors.New("invalid review marker")
	}
	// Read the category before claiming the turn. A later Stop may remove both markers.
	category, err := os.Lstat(lineage)
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	if category != nil && (!category.Mode().IsRegular() || category.Size() != 0) {
		return nil, errors.New("invalid lineage marker")
	}
	// Only the winning Stop invocation may block, even with concurrent callbacks.
	if created, err := createMarker(reviewed); err != nil || !created {
		return object{}, err
	}
	removeMarker(pending)
	removeMarker(lineage)
	reason := "本轮使用过或尝试调用过 " + name + " 的非查询工具。结束前请按 " + name + "-business-knowledge 技能检查本轮" +
		"是否出现值得长期复用且难以简单还原的业务逻辑，优先关注指标口径、业务条件、计算规则及例外。" +
		"按技能记录来源，推断及尚未确认的内容标记为待确认。" +
		"简单资源信息、可直接查询或简单推导的事实、一次性参数、秘密和原始数据不自动入库。" +
		"仅对符合条件的新信息查重并按授权维护，已复核的内容无需重复处理。"
	if category != nil {
		reason += "同时按 " + name + "-lineage 技能主动创建和更新本轮字段血缘，无需用户另行提醒。区分草稿与发布，查询、失败、仅受理或结果未知都不能证明变更生效。" +
			"核实实际生效的字段来源、加工规则、条件依赖及版本绑定。用 lineage_resolve 查重，首次登记也要创建资产、字段和规则，已有登记只补缺或修订差异。" +
			"在持续授权或已批准方案范围内，用 lineage_change_preview 核对差异，再用 lineage_change_apply_checked 提交并双向复查，已覆盖的操作不重复询问。" +
			"无变化不写，证据不足不猜，授权不足主动提出具体方案。报告批次及未登记原因，不将业务成功当作血缘已完成。"
	} else {
		reason += "如本轮还实际改变了字段来源、加工规则或版本绑定，按同环境血缘技能主动查重并在授权内维护。单纯执行已有任务、维护知识或提交血缘不触发新一轮登记。"
	}
	reason += "此提示不授予新权限，也不代表方案已获认可。遵守当前任务范围、权限及多操作方案确认要求，" +
		"未明确要求线上时不连接线上，结果未知按原操作核对，不重放。没有待处理事项则直接完成原答复。"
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

func cleanExpired(dir string, now time.Time) error {
	info, err := os.Lstat(dir)
	if err != nil {
		return err
	}
	if !info.IsDir() {
		return errors.New("invalid review directory")
	}
	// Separate hook processes share one hourly sweep, including concurrent callbacks.
	stamp := filepath.Join(dir, ".sweep-"+now.UTC().Format("2006010215"))
	if created, err := createMarker(stamp); err != nil || !created {
		return err
	}
	entries, err := os.ReadDir(dir)
	if err != nil {
		removeMarker(stamp)
		return err
	}
	before := now.Add(-24 * time.Hour)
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
