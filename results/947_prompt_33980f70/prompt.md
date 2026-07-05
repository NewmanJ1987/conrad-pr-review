You are a principal software engineer and expert code reviewer.
Your task is to analyze the following GitHub Pull Request and reconstruct the developer's 'Chain of Thought'.
Explain step-by-step why the developer must have made these changes, the logical sequence of their decisions,
and how different parts of the changes relate to each other.


=== PULL REQUEST DETAILS ===
Title: Add secret key validation rule
Description:
## Summary
- add validation for secret mappings without `key`
- register the rule
- test new validation logic

## Testing
- `go test -tags="no_duckdb_arrow" $(go list ./... | grep -v '/cloud-integration-tests/')`

------
https://chatgpt.com/codex/tasks/task_e_6880f3db28d48320a76308e2759de9e4
Files Changed:
- pkg/lint/list.go
- pkg/lint/rules.go
- pkg/lint/rules_test.go

=== TARGET COMMIT DETAIL ===
Commit SHA: 33980f70cec2934de09e2ddadbf1d894fdcee736
Commit Message: Add validation for secrets missing key
Commit Diff:
```diff
diff --git a/pkg/lint/list.go b/pkg/lint/list.go
index 36af9c44d9..83851dccdf 100644
--- a/pkg/lint/list.go
+++ b/pkg/lint/list.go
@@ -78,6 +78,13 @@ func GetRules(fs afero.Fs, finder repoFinder, excludeWarnings bool, parser *sqlp
 			AssetValidator:   EnsureTypeIsCorrectForASingleAsset,
 			ApplicableLevels: []Level{LevelAsset},
 		},
+		&SimpleRule{
+			Identifier:       "secret-mapping-key-exists",
+			Fast:             true,
+			Severity:         ValidatorSeverityCritical,
+			AssetValidator:   EnsureSecretMappingsHaveKeyForASingleAsset,
+			ApplicableLevels: []Level{LevelAsset},
+		},
 		&SimpleRule{
 			Identifier:       "acyclic-pipeline",
 			Fast:             true,
diff --git a/pkg/lint/rules.go b/pkg/lint/rules.go
index 89f02a6326..b8265365aa 100644
--- a/pkg/lint/rules.go
+++ b/pkg/lint/rules.go
@@ -50,6 +50,7 @@ const (
 
 	pipelineConcurrencyMustBePositive = "Pipeline concurrency must be 1 or greater"
 	assetTierMustBeBetweenOneAndFive  = "Asset tier must be between 1 and 5"
+	secretMappingKeyMustExist         = "Secrets must have a `key` attribute"
 
 	materializationStrategyIsNotSupportedForViews     = "Materialization strategy is not supported for views"
 	materializationPartitionByNotSupportedForViews    = "Materialization partition by is not supported for views because views cannot be partitioned"
@@ -1296,3 +1297,18 @@ func EnsureAssetTierIsValidForASingleAsset(ctx context.Context, p *pipeline.Pipe
 
 	return issues, nil
 }
+
+func EnsureSecretMappingsHaveKeyForASingleAsset(ctx context.Context, p *pipeline.Pipeline, asset *pipeline.Asset) ([]*Issue, error) {
+	issues := make([]*Issue, 0)
+
+	for _, m := range asset.Secrets {
+		if strings.TrimSpace(m.SecretKey) == "" {
+			issues = append(issues, &Issue{
+				Task:        asset,
+				Description: secretMappingKeyMustExist,
+			})
+		}
+	}
+
+	return issues, nil
+}
diff --git a/pkg/lint/rules_test.go b/pkg/lint/rules_test.go
index ef958bf54d..42eb446d06 100644
--- a/pkg/lint/rules_test.go
+++ b/pkg/lint/rules_test.go
@@ -2665,3 +2665,51 @@ func TestEnsureAssetTierIsValidForASingleAsset(t *testing.T) {
 		})
 	}
 }
+
+func TestEnsureSecretMappingsHaveKeyForASingleAsset(t *testing.T) {
+	t.Parallel()
+
+	tests := []struct {
+		name    string
+		asset   *pipeline.Asset
+		want    []*Issue
+		wantErr bool
+	}{
+		{
+			name: "secret without key returns issue",
+			asset: &pipeline.Asset{
+				Secrets: []pipeline.SecretMapping{{SecretKey: "", InjectedKey: "SENTRY_DSN"}},
+			},
+			want: []*Issue{
+				{
+					Task:        &pipeline.Asset{Secrets: []pipeline.SecretMapping{{SecretKey: "", InjectedKey: "SENTRY_DSN"}}},
+					Description: secretMappingKeyMustExist,
+				},
+			},
+			wantErr: false,
+		},
+		{
+			name: "all secrets have keys",
+			asset: &pipeline.Asset{
+				Secrets: []pipeline.SecretMapping{
+					{SecretKey: "GCP", InjectedKey: "GCP"},
+					{SecretKey: "SENTRY_DSN", InjectedKey: ""},
+				},
+			},
+			want:    []*Issue{},
+			wantErr: false,
+		},
+	}
+
+	for _, tt := range tests {
+		t.Run(tt.name, func(t *testing.T) {
+			t.Parallel()
+			got, err := EnsureSecretMappingsHaveKeyForASingleAsset(context.Background(), &pipeline.Pipeline{}, tt.asset)
+			if (err != nil) != tt.wantErr {
+				t.Errorf("EnsureSecretMappingsHaveKeyForASingleAsset() error = %v, wantErr %v", err, tt.wantErr)
+				return
+			}
+			assert.Equal(t, tt.want, got)
+		})
+	}
+}

```

=== FULL PULL REQUEST DIFF ===
```diff
diff --git a/pkg/lint/list.go b/pkg/lint/list.go
index 36af9c44d9..83851dccdf 100644
--- a/pkg/lint/list.go
+++ b/pkg/lint/list.go
@@ -78,6 +78,13 @@ func GetRules(fs afero.Fs, finder repoFinder, excludeWarnings bool, parser *sqlp
 			AssetValidator:   EnsureTypeIsCorrectForASingleAsset,
 			ApplicableLevels: []Level{LevelAsset},
 		},
+		&SimpleRule{
+			Identifier:       "secret-mapping-key-exists",
+			Fast:             true,
+			Severity:         ValidatorSeverityCritical,
+			AssetValidator:   EnsureSecretMappingsHaveKeyForASingleAsset,
+			ApplicableLevels: []Level{LevelAsset},
+		},
 		&SimpleRule{
 			Identifier:       "acyclic-pipeline",
 			Fast:             true,
diff --git a/pkg/lint/rules.go b/pkg/lint/rules.go
index 89f02a6326..b8265365aa 100644
--- a/pkg/lint/rules.go
+++ b/pkg/lint/rules.go
@@ -50,6 +50,7 @@ const (
 
 	pipelineConcurrencyMustBePositive = "Pipeline concurrency must be 1 or greater"
 	assetTierMustBeBetweenOneAndFive  = "Asset tier must be between 1 and 5"
+	secretMappingKeyMustExist         = "Secrets must have a `key` attribute"
 
 	materializationStrategyIsNotSupportedForViews     = "Materialization strategy is not supported for views"
 	materializationPartitionByNotSupportedForViews    = "Materialization partition by is not supported for views because views cannot be partitioned"
@@ -1296,3 +1297,18 @@ func EnsureAssetTierIsValidForASingleAsset(ctx context.Context, p *pipeline.Pipe
 
 	return issues, nil
 }
+
+func EnsureSecretMappingsHaveKeyForASingleAsset(ctx context.Context, p *pipeline.Pipeline, asset *pipeline.Asset) ([]*Issue, error) {
+	issues := make([]*Issue, 0)
+
+	for _, m := range asset.Secrets {
+		if strings.TrimSpace(m.SecretKey) == "" {
+			issues = append(issues, &Issue{
+				Task:        asset,
+				Description: secretMappingKeyMustExist,
+			})
+		}
+	}
+
+	return issues, nil
+}
diff --git a/pkg/lint/rules_test.go b/pkg/lint/rules_test.go
index ef958bf54d..42eb446d06 100644
--- a/pkg/lint/rules_test.go
+++ b/pkg/lint/rules_test.go
@@ -2665,3 +2665,51 @@ func TestEnsureAssetTierIsValidForASingleAsset(t *testing.T) {
 		})
 	}
 }
+
+func TestEnsureSecretMappingsHaveKeyForASingleAsset(t *testing.T) {
+	t.Parallel()
+
+	tests := []struct {
+		name    string
+		asset   *pipeline.Asset
+		want    []*Issue
+		wantErr bool
+	}{
+		{
+			name: "secret without key returns issue",
+			asset: &pipeline.Asset{
+				Secrets: []pipeline.SecretMapping{{SecretKey: "", InjectedKey: "SENTRY_DSN"}},
+			},
+			want: []*Issue{
+				{
+					Task:        &pipeline.Asset{Secrets: []pipeline.SecretMapping{{SecretKey: "", InjectedKey: "SENTRY_DSN"}}},
+					Description: secretMappingKeyMustExist,
+				},
+			},
+			wantErr: false,
+		},
+		{
+			name: "all secrets have keys",
+			asset: &pipeline.Asset{
+				Secrets: []pipeline.SecretMapping{
+					{SecretKey: "GCP", InjectedKey: "GCP"},
+					{SecretKey: "SENTRY_DSN", InjectedKey: ""},
+				},
+			},
+			want:    []*Issue{},
+			wantErr: false,
+		},
+	}
+
+	for _, tt := range tests {
+		t.Run(tt.name, func(t *testing.T) {
+			t.Parallel()
+			got, err := EnsureSecretMappingsHaveKeyForASingleAsset(context.Background(), &pipeline.Pipeline{}, tt.asset)
+			if (err != nil) != tt.wantErr {
+				t.Errorf("EnsureSecretMappingsHaveKeyForASingleAsset() error = %v, wantErr %v", err, tt.wantErr)
+				return
+			}
+			assert.Equal(t, tt.want, got)
+		})
+	}
+}

```

=== INSTRUCTIONS FOR YOUR ANALYSIS ===
Provide a comprehensive, high-quality analysis structured in Markdown format in a downloadable file. Focus on:
1. **Summary of Intent**: What is the core problem being solved or feature being added?
2. **Chain of Thought & Logical Sequence**: Reconstruct the developer's step-by-step progression.
   - E.g., 'To achieve X, the developer first defined interface Y, then updated implementation Z, and finally wired it into UI A.'
3. **Key Design Decisions**: Highlight why they chose this specific design or pattern.
4. **Detailed Code Walkthrough**: Explain key parts of the diff and their functional purpose.
5. **Insights / Potential Edge Cases**: Point out any potential side-effects, test cases needed, or architectural implications.
6. **Do not look ahead**: If you are given a specific commit of a pr, only run your run analysis up to that point. Do not run your analysis further than that point.

Write the analysis now:
