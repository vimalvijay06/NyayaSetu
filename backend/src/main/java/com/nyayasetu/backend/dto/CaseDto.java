package com.nyayasetu.backend.dto;

import java.util.UUID;

public record CaseDto(
    UUID id,
    String workflowType,
    String caseCategory,
    String status,
    String problemDescription,
    String cnr
) {}
