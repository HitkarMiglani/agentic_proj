from fastapi import APIRouter, Depends, Response
from sqlalchemy import select

from apps.api import generation
from apps.api.deps import Ctx, get_ctx
from apps.api.orm import Job, Resume, Skill
from apps.api.repositories import ScopedRepo
from apps.api.schemas import JobIn, JobOut, JobSummary, ResumeIn, ResumeOut, ResumeSummary
from engine.jd import resolve_requirement_skills
from engine.weights import base_weights, normalised_weights

router = APIRouter()


@router.post("/jobs", response_model=JobOut, status_code=201)
async def create_job(body: JobIn, ctx: Ctx = Depends(get_ctx)) -> Job:
    services = ctx.services
    parsed = await services.llm.parse_jd(body.raw_text)
    id_by_slug = {s.slug: s.id for s in ctx.session.scalars(select(Skill))}
    parsed = resolve_requirement_skills(
        parsed, services.taxonomy.alias_to_slug, id_by_slug, services.params.alias_fuzzy_ratio
    )
    weights = normalised_weights(base_weights(parsed.requirements, services.params))
    stored = parsed.model_dump(mode="json")
    for requirement, weight in zip(stored["requirements"], weights, strict=True):
        requirement["weight"] = round(float(weight), 4)
    job = ScopedRepo(ctx.session, ctx.candidate.id, Job).add(
        raw_text=body.raw_text, family=parsed.family, seniority=parsed.seniority, parsed=stored
    )
    ctx.session.commit()
    return job


@router.get("/jobs", response_model=list[JobSummary])
def list_jobs(ctx: Ctx = Depends(get_ctx)) -> list[JobSummary]:
    jobs = ScopedRepo(ctx.session, ctx.candidate.id, Job).list()
    return [
        JobSummary(
            id=j.id,
            title=str(j.parsed.get("title", "")),
            family=j.family,
            seniority=j.seniority,
            created_at=j.created_at,
        )
        for j in reversed(jobs)
    ]


@router.get("/jobs/{job_id}", response_model=JobOut)
def read_job(job_id: int, ctx: Ctx = Depends(get_ctx)) -> Job:
    return ScopedRepo(ctx.session, ctx.candidate.id, Job).get(job_id)


@router.get("/jobs/{job_id}/resumes", response_model=list[ResumeSummary])
def list_job_resumes(job_id: int, ctx: Ctx = Depends(get_ctx)) -> list[Resume]:
    ScopedRepo(ctx.session, ctx.candidate.id, Job).get(job_id)
    resumes = ScopedRepo(ctx.session, ctx.candidate.id, Resume).list(Resume.job_id == job_id)
    return sorted(resumes, key=lambda r: r.version, reverse=True)


@router.post("/jobs/{job_id}/resumes", response_model=ResumeOut, status_code=201)
async def create_resume(job_id: int, body: ResumeIn, ctx: Ctx = Depends(get_ctx)) -> Resume:
    return await generation.generate_resume(ctx, job_id, set(body.pins), set(body.excludes))


@router.get("/resumes/{resume_id}", response_model=ResumeOut)
def read_resume(resume_id: int, ctx: Ctx = Depends(get_ctx)) -> Resume:
    return ScopedRepo(ctx.session, ctx.candidate.id, Resume).get(resume_id)


@router.get("/resumes/{resume_id}/pdf")
def download_resume(resume_id: int, ctx: Ctx = Depends(get_ctx)) -> Response:
    resume = ScopedRepo(ctx.session, ctx.candidate.id, Resume).get(resume_id)
    return Response(
        content=resume.pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="resume-{resume.id}.pdf"'},
    )
