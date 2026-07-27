package com.nyayasetu.backend.integration;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

@Component
public class AiServiceClient {

    @Value("${nyayasetu.ai-service.url:http://localhost:8000}")
    private String aiServiceBaseUrl;

    private final RestTemplate restTemplate;

    public AiServiceClient() {
        this.restTemplate = new RestTemplate();
    }

    public String checkHealth() {
        return restTemplate.getForObject(aiServiceBaseUrl + "/health", String.class);
    }
}
