import type {
  WorkloadInput,
  RecommendResponse,
  RecommendationItem,
  PerformanceClass,
  ServerSpecification,
} from '../types';
import { MOCK_SERVER_CATALOG } from '../data/mockServers';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

class ApiHttpError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiHttpError';
    this.status = status;
  }
}

/**
 * Recommendation API Client
 * 
 * Responsible for communicating with the FastAPI ML backend via `POST /recommend`.
 */
export const recommendationApi = {
  /**
   * Primary recommendation endpoint
   * Sends user workload parameters and preferences to backend or mock provider.
   */
  async getRecommendations(
    input: WorkloadInput,
    onProgress?: (progress: { stageIndex: number; count: number; total: number }) => void
  ): Promise<RecommendResponse> {
    if (onProgress) {
      onProgress({ stageIndex: 0, count: 0, total: 14 });
      await sleep(150);
      onProgress({ stageIndex: 1, count: 6, total: 14 });
      await sleep(150);
      onProgress({ stageIndex: 2, count: 12, total: 14 });
    }

    let response: Response;
    try {
      response = await fetch(`${API_BASE_URL}/recommend`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          jobs_per_minute: Number(input.jobsPerMinute),
          jobs_per_5_minutes: Number(input.jobsPer5Minutes),
          jobs_per_15_minutes: Number(input.jobsPer15Minutes),
          avg_receive_kbps: Number(input.avgReceiveKbps),
          avg_transmit_kbps: Number(input.avgTransmitKbps),
          provider: input.provider,
          region: input.region,
          max_price: input.maxPrice !== '' ? Number(input.maxPrice) : null,
          priority: input.priority,
          min_ram_gb: input.minRamGB ? Number(input.minRamGB) : null,
        }),
      });
    } catch (err) {
      console.warn('Backend API unreachable, falling back to local heuristic evaluation:', err);
      return simulateMockEvaluation(input, onProgress);
    }

    if (!response.ok) {
      let detail = `Backend returned HTTP status ${response.status}`;
      try {
        const errBody = await response.json();
        if (errBody?.message) {
          detail = errBody.message;
        } else if (typeof errBody?.detail === 'string') {
          detail = errBody.detail;
        }
      } catch {
        // Ignore JSON parse errors on non-JSON error responses
      }
      throw new ApiHttpError(response.status, detail);
    }

    if (onProgress) {
      onProgress({ stageIndex: 3, count: 14, total: 14 });
    }

    const rawData: RecommendResponse = await response.json();
    rawData.isFallback = false;
    rawData.backendMessage = 'Evaluated dynamically using live Machine Learning backend models.';
    if (rawData && rawData.recommendations) {
      rawData.recommendations = rawData.recommendations.map((rec) => {
        const s = (rec.server || {}) as Partial<ServerSpecification> & Record<string, unknown>;
        return {
          ...rec,
          server: {
            id: String(s.id ?? ''),
            provider: (s.provider as 'AWS' | 'Azure') || 'AWS',
            instanceName: String(s.instanceName ?? s.instance_name ?? ''),
            vcpu: Number(s.vcpu ?? 0),
            memoryGB: Number(s.memoryGB ?? s.memory_gb ?? 0),
            storageGB: Number(s.storageGB ?? s.storage_gb ?? 0),
            cpuSpeed: String(s.cpuSpeed ?? s.cpu_speed_desc ?? s.cpu_speed ?? ''),
            networkTier: String(s.networkTier ?? s.network_tier ?? ''),
            estimatedPricePerMonth: Number(s.estimatedPricePerMonth ?? s.monthly_price_inr ?? 0),
            region: String(s.region ?? ''),
          },
        };
      });
    }
    return rawData;
  },
};

function estimateMockMetrics(server: ServerSpecification, input: WorkloadInput): {
  cpuClass: PerformanceClass;
  memClass: PerformanceClass;
  respClass: PerformanceClass;
  score: number;
} {
  const jobsAvg =
    (Number(input.jobsPerMinute) + Number(input.jobsPer5Minutes) + Number(input.jobsPer15Minutes)) / 3 || 55;
  const netKbps = (Number(input.avgReceiveKbps) + Number(input.avgTransmitKbps)) / 2 || 100;

  const cpuRatio = jobsAvg / Math.max(1, server.vcpu * 35);
  const cpuClass: PerformanceClass =
    cpuRatio > 1.3 ? 'High' : cpuRatio > 0.75 ? 'Medium' : cpuRatio > 0.35 ? 'Low' : 'Very Low';

  const memNeedGB = Math.max(2, jobsAvg * 0.05 + netKbps * 0.005);
  const memRatio = memNeedGB / Math.max(1, server.memoryGB);
  const memClass: PerformanceClass =
    memRatio > 1.1 ? 'High' : memRatio > 0.65 ? 'Medium' : memRatio > 0.3 ? 'Low' : 'Very Low';

  const respRatio = (cpuRatio + netKbps / 2000) / 2;
  const respClass: PerformanceClass =
    respRatio > 1.1 ? 'High' : respRatio > 0.65 ? 'Medium' : respRatio > 0.3 ? 'Low' : 'Very Low';

  const classScores: Record<PerformanceClass, number> = {
    'Very Low': 96,
    Low: 90,
    Medium: 76,
    High: 35,
  };
  const perfScore =
    0.35 * classScores[cpuClass] + 0.35 * classScores[memClass] + 0.30 * classScores[respClass];
  const budget = input.maxPrice !== '' && Number(input.maxPrice) > 0 ? Number(input.maxPrice) : 50000;
  const priceScore =
    server.estimatedPricePerMonth <= budget
      ? 100 - (server.estimatedPricePerMonth / budget) * 35
      : Math.max(0, 60 - ((server.estimatedPricePerMonth - budget) / budget) * 100);

  const rawScore =
    input.priority === 'cheapest'
      ? 0.25 * perfScore + 0.75 * priceScore
      : input.priority === 'performance'
      ? 0.85 * perfScore + 0.15 * priceScore
      : 0.60 * perfScore + 0.40 * priceScore;

  return {
    cpuClass,
    memClass,
    respClass,
    score: Math.max(0, Math.min(100, Math.round(rawScore))),
  };
}

/**
 * Realistic frontend mock evaluation simulator when backend is genuinely unreachable.
 */
async function simulateMockEvaluation(
  input: WorkloadInput,
  onProgress?: (progress: { stageIndex: number; count: number; total: number }) => void
): Promise<RecommendResponse> {
  const totalServers = MOCK_SERVER_CATALOG.length;

  if (onProgress) {
    onProgress({ stageIndex: 0, count: 0, total: totalServers });
    await sleep(300);
    onProgress({ stageIndex: 1, count: Math.floor(totalServers * 0.4), total: totalServers });
    await sleep(300);
    onProgress({ stageIndex: 2, count: Math.floor(totalServers * 0.8), total: totalServers });
    await sleep(350);
    onProgress({ stageIndex: 3, count: totalServers, total: totalServers });
    await sleep(200);
  }

  const maxBudget = input.maxPrice !== '' ? Number(input.maxPrice) : Infinity;
  const minRam = input.minRamGB ? Number(input.minRamGB) : 0;

  // Non-price filter (provider, region, minRam)
  const nonPriceCandidates = MOCK_SERVER_CATALOG.filter((s) => {
    if (input.provider !== 'all' && s.provider !== input.provider) return false;
    if (input.region !== 'all' && s.region !== input.region) return false;
    if (minRam > 0 && s.memoryGB < minRam) return false;
    return true;
  });

  if (nonPriceCandidates.length === 0) {
    return {
      success: false,
      recommendations: [],
      totalCandidatesEvaluated: totalServers,
      filteredOutCount: totalServers,
      emptyStateReason:
        'No cloud servers satisfy your selected provider, region, and minimum RAM constraints. Please relax constraints.',
      isFallback: true,
      backendMessage: 'Backend ML service is offline or unreachable. Evaluation was performed using local catalog heuristics.',
    };
  }

  const lowestMatchingPrice = Math.min(...nonPriceCandidates.map((s) => s.estimatedPricePerMonth));
  if (maxBudget < lowestMatchingPrice) {
    return {
      success: false,
      recommendations: [],
      totalCandidatesEvaluated: totalServers,
      filteredOutCount: totalServers,
      cheapestSuitablePrice: lowestMatchingPrice,
      emptyStateReason: `Your maximum budget of ₹${maxBudget.toLocaleString('en-IN')}/month is below the minimum viable server configuration matching your filters (₹${lowestMatchingPrice.toLocaleString('en-IN')}/month).`,
      isFallback: true,
      backendMessage: 'Backend ML service is offline or unreachable. Evaluation was performed using local catalog heuristics.',
    };
  }

  const candidates = nonPriceCandidates.filter((s) => s.estimatedPricePerMonth <= maxBudget);
  const evaluated = candidates.map((server) => ({
    server,
    ...estimateMockMetrics(server, input),
  }));

  const balancedPick = [...evaluated].sort((a, b) => b.score - a.score || a.server.estimatedPricePerMonth - b.server.estimatedPricePerMonth)[0];
  const usedIds = new Set<string>([balancedPick.server.id]);

  const recommendations: RecommendationItem[] = [
    buildMockItem(balancedPick, 'balanced', 'BEST BALANCED', 'scale'),
  ];

  const cheapestPool = [...evaluated].sort(
    (a, b) => a.server.estimatedPricePerMonth - b.server.estimatedPricePerMonth
  );
  const cheapestPick = cheapestPool.find((c) => !usedIds.has(c.server.id));
  if (cheapestPick) {
    usedIds.add(cheapestPick.server.id);
    recommendations.push(buildMockItem(cheapestPick, 'cheapest', 'CHEAPEST SUITABLE', 'tag'));
  }

  const perfPool = [...evaluated].sort(
    (a, b) =>
      b.server.vcpu - a.server.vcpu ||
      b.server.memoryGB - a.server.memoryGB ||
      a.server.estimatedPricePerMonth - b.server.estimatedPricePerMonth
  );
  const perfPick = perfPool.find((c) => !usedIds.has(c.server.id));
  if (perfPick) {
    usedIds.add(perfPick.server.id);
    recommendations.push(buildMockItem(perfPick, 'performance', 'BEST PERFORMANCE', 'zap'));
  }

  // Standardized compromise check matching backend (>= 32 GB RAM + cheapest priority)
  let compromiseNote: string | undefined;
  if (minRam >= 32 && input.priority === 'cheapest') {
    const cheapestRamOption = (cheapestPick ?? balancedPick).server;
    compromiseNote = `Your preferred priority is "Cheapest", but your workload specifies a ${minRam} GB RAM requirement. The lowest-cost server meeting this constraint is ${cheapestRamOption.provider} ${cheapestRamOption.instanceName} at ₹${cheapestRamOption.estimatedPricePerMonth.toLocaleString('en-IN')}/month.`;
  }

  return {
    success: true,
    recommendations,
    totalCandidatesEvaluated: totalServers,
    filteredOutCount: totalServers - candidates.length,
    compromiseExplanation: compromiseNote,
    isFallback: true,
    backendMessage:
      'Backend ML service is currently offline or unreachable. Showing sample recommendations generated using local catalog heuristics for demonstration.',
  };
}

function buildMockItem(
  entry: {
    server: ServerSpecification;
    cpuClass: PerformanceClass;
    memClass: PerformanceClass;
    respClass: PerformanceClass;
    score: number;
  },
  category: 'balanced' | 'cheapest' | 'performance',
  categoryLabel: string,
  categoryBadge: 'scale' | 'tag' | 'zap'
): RecommendationItem {
  const { server, cpuClass, memClass, respClass, score } = entry;
  return {
    category,
    categoryLabel,
    categoryBadge,
    server,
    suitabilityScore: score,
    predictedPerformance: {
      cpuUtilization: {
        class: cpuClass,
        description:
          cpuClass === 'High'
            ? 'Approaching server CPU capacity during burst periods; close monitoring advised.'
            : `${cpuClass} estimated CPU load for the specified workload.`,
      },
      memoryUtilization: {
        class: memClass,
        description:
          memClass === 'High'
            ? 'High estimated memory pressure; risk of out-of-memory under spikes.'
            : `${memClass} estimated memory pressure with ${server.memoryGB} GB RAM.`,
      },
      responseTime: {
        class: respClass,
        description:
          respClass === 'High'
            ? 'Elevated response time expected under peak traffic.'
            : `${respClass} expected response latency.`,
      },
    },
    rationale:
      category === 'balanced'
        ? `Balanced compute (${server.vcpu} vCPU) and ${server.memoryGB} GB RAM for your workload.`
        : category === 'cheapest'
        ? `Lowest monthly cost (₹${server.estimatedPricePerMonth.toLocaleString('en-IN')}/month) matching your constraints.`
        : `Highest capacity option (${server.vcpu} vCPU, ${server.memoryGB} GB RAM) for peak demand.`,
    advantages: [
      `${server.vcpu} vCPU and ${server.memoryGB} GB RAM hardware profile`,
      `Network tier: ${server.networkTier}`,
    ],
    tradeoffs: [
      cpuClass === 'High' || memClass === 'High'
        ? 'Elevated resource pressure predicted under peak workload'
        : 'Evaluate regional failover requirements for production workloads',
    ],
  };
}

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
