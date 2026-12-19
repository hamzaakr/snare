{{/* Shared helpers for the Snare chart. */}}

{{- define "snare.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "snare.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- $name := default .Chart.Name .Values.nameOverride -}}
{{- if contains $name .Release.Name -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{- define "snare.labels" -}}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ include "snare.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}

{{- define "snare.selectorLabels" -}}
app.kubernetes.io/name: {{ include "snare.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{/* dict "root" . "component" "api" */}}
{{- define "snare.componentName" -}}
{{- printf "%s-%s" (include "snare.fullname" .root) .component | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{/* dict "root" . "name" "api" -> ghcr.io/hamzaakr/snare/api:TAG */}}
{{- define "snare.image" -}}
{{- printf "%s/%s/%s:%s" .root.Values.image.registry .root.Values.image.repository .name (default .root.Chart.AppVersion .root.Values.image.tag) -}}
{{- end -}}

{{- define "snare.configName" -}}
{{- printf "%s-config" (include "snare.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "snare.secretName" -}}
{{- if .Values.secrets.existingSecret -}}
{{- .Values.secrets.existingSecret -}}
{{- else -}}
{{- printf "%s-secrets" (include "snare.fullname" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}

{{/* Address of the API service, used by sensors. */}}
{{- define "snare.apiUrl" -}}
{{- printf "http://%s:%v" (include "snare.componentName" (dict "root" . "component" "api")) .Values.api.port -}}
{{- end -}}

{{/*
Deployment for one component.
dict keys: root, component, image (short image name), uid, replicas, cfg (values block with resources),
command (list), fullImage (optional, overrides image), fsGroup (optional),
ports (list of {name, containerPort}), probe (map, rendered as liveness and readiness),
extraVolumeMounts / extraVolumes (raw lists),
env (list), secrets (bool, default true: mount the platform Secret and ConfigMap), readOnly (bool),
scratch (list of extra emptyDir mount paths)
*/}}
{{- define "snare.workload" -}}
{{- $root := .root -}}
{{- $component := .component -}}
{{- $secrets := ne (.secrets | toString) "false" -}}
{{- $readOnly := true -}}
{{- if hasKey . "readOnly" -}}{{- $readOnly = .readOnly -}}{{- end -}}
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "snare.componentName" (dict "root" $root "component" $component) }}
  labels:
    {{- include "snare.labels" $root | nindent 4 }}
    app.kubernetes.io/component: {{ $component }}
spec:
  {{- $hpa := index ($root.Values.autoscaling | default dict) $component | default dict }}
  {{- if not $hpa.enabled }}
  replicas: {{ .replicas | default 1 }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "snare.selectorLabels" $root | nindent 6 }}
      app.kubernetes.io/component: {{ $component }}
  template:
    metadata:
      labels:
        {{- include "snare.selectorLabels" $root | nindent 8 }}
        app.kubernetes.io/component: {{ $component }}
    spec:
      {{- with $root.Values.imagePullSecrets }}
      imagePullSecrets:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      securityContext:
        {{- toYaml $root.Values.podSecurityContext | nindent 8 }}
        runAsUser: {{ .uid }}
        runAsGroup: {{ .uid }}
        {{- with .fsGroup }}
        fsGroup: {{ . }}
        {{- end }}
      {{- with .nodeSelector | default $root.Values.nodeSelector }}
      nodeSelector:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- with $root.Values.tolerations }}
      tolerations:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- with $root.Values.affinity }}
      affinity:
        {{- toYaml . | nindent 8 }}
      {{- end }}
      {{- if $root.Values.highAvailability.spreadAcrossNodes }}
      topologySpreadConstraints:
        {{- range $key := list "kubernetes.io/hostname" "topology.kubernetes.io/zone" }}
        - maxSkew: 1
          topologyKey: {{ $key }}
          whenUnsatisfiable: ScheduleAnyway
          labelSelector:
            matchLabels:
              {{- include "snare.selectorLabels" $root | nindent 14 }}
              app.kubernetes.io/component: {{ $component }}
        {{- end }}
      {{- end }}
      containers:
        - name: {{ $component }}
          image: {{ if .fullImage }}{{ .fullImage | quote }}{{ else }}{{ include "snare.image" (dict "root" $root "name" .image) | quote }}{{ end }}
          imagePullPolicy: {{ $root.Values.image.pullPolicy }}
          {{- with .command }}
          command:
            {{- toYaml . | nindent 12 }}
          {{- end }}
          {{- with .ports }}
          ports:
            {{- range . }}
            - name: {{ .name }}
              containerPort: {{ .containerPort }}
              {{- with .protocol }}
              protocol: {{ . }}
              {{- end }}
            {{- end }}
          {{- end }}
          {{- if $secrets }}
          envFrom:
            - configMapRef:
                name: {{ include "snare.configName" $root }}
            - secretRef:
                name: {{ include "snare.secretName" $root }}
          {{- end }}
          {{- with .env }}
          env:
            {{- toYaml . | nindent 12 }}
          {{- end }}
          securityContext:
            {{- toYaml $root.Values.securityContext | nindent 12 }}
            readOnlyRootFilesystem: {{ $readOnly }}
          resources:
            {{- toYaml .cfg.resources | nindent 12 }}
          {{- with .probe }}
          livenessProbe:
            {{- toYaml . | nindent 12 }}
          readinessProbe:
            {{- toYaml . | nindent 12 }}
          {{- end }}
          volumeMounts:
            - name: tmp
              mountPath: /tmp
            {{- range $i, $path := .scratch }}
            - name: scratch-{{ $i }}
              mountPath: {{ $path }}
            {{- end }}
            {{- with .extraVolumeMounts }}
            {{- toYaml . | nindent 12 }}
            {{- end }}
      volumes:
        - name: tmp
          emptyDir: {}
        {{- range $i, $path := .scratch }}
        - name: scratch-{{ $i }}
          emptyDir: {}
        {{- end }}
        {{- with .extraVolumes }}
        {{- toYaml . | nindent 8 }}
        {{- end }}
{{- end -}}

{{/* Service. dict keys: root, component, svc (values block with type, annotations), ports (list of {name, port, targetPort, protocol (default TCP)}) */}}
{{- define "snare.service" -}}
apiVersion: v1
kind: Service
metadata:
  name: {{ include "snare.componentName" (dict "root" .root "component" .component) }}
  labels:
    {{- include "snare.labels" .root | nindent 4 }}
    app.kubernetes.io/component: {{ .component }}
  {{- with .svc.annotations }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  type: {{ .svc.type | default "ClusterIP" }}
  selector:
    {{- include "snare.selectorLabels" .root | nindent 4 }}
    app.kubernetes.io/component: {{ .component }}
  ports:
    {{- range .ports }}
    - name: {{ .name }}
      port: {{ .port }}
      targetPort: {{ .targetPort }}
      protocol: {{ .protocol | default "TCP" }}
    {{- end }}
{{- end -}}

{{/* Env of the API and worker for the analytics plane: the ClickHouse reader password
from analytics.clickhouse.existingSecret. Renders a YAML list (empty when unused). */}}
{{- define "snare.analyticsEnv" -}}
{{- $ch := .Values.analytics.clickhouse -}}
{{- if and .Values.analytics.enabled $ch.existingSecret -}}
- name: SNARE__CLICKHOUSE_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ $ch.existingSecret }}
      key: {{ $ch.passwordKey }}
{{- if $ch.maintenanceUser }}
- name: SNARE__CLICKHOUSE_MAINTENANCE_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ $ch.existingSecret }}
      key: {{ $ch.maintenancePasswordKey }}
{{- end }}
{{- else -}}
[]
{{- end -}}
{{- end -}}
