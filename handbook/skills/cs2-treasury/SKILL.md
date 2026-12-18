---
name: cs2-treasury
description: 检查赤字、贷款和服务扩建的支付能力。
---

先算维持现状的月结余和现金还能撑多久。分开计算建造费、每月维护费、利息和实际税收。利息已计入 balance。用 balance 加回 LoanInterest 看免息时的经营缺口。
现金为负时别重复申请还本，别借新债填持续赤字。贷款申请后短步推进，回读 currentLoan.amount。
先查 get_budget(kind=service)、get_services 及 list_notifications，确认哪些是必需服务、余量和使用人数。信息缺失时本步只读。当前权限不支持关停整座设施、申请延期、破产保护或重开存档。不得凭维护费排名直接停供。
比较维持现状与调低一项过剩服务预算。仅在确认有余量且可撤回时小幅试调，复查结余、服务和居民数。出现缺口就恢复。
