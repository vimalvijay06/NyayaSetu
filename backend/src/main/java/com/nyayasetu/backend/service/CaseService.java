package com.nyayasetu.backend.service;

import com.nyayasetu.backend.entity.CaseEntity;
import com.nyayasetu.backend.repository.CaseRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class CaseService {

    private final CaseRepository caseRepository;

    public CaseService(CaseRepository caseRepository) {
        this.caseRepository = caseRepository;
    }

    public List<CaseEntity> getAllCases() {
        return caseRepository.findAll();
    }

    public Optional<CaseEntity> getCaseById(UUID id) {
        return caseRepository.findById(id);
    }

    public CaseEntity createCase(CaseEntity caseEntity) {
        return caseRepository.save(caseEntity);
    }
}
