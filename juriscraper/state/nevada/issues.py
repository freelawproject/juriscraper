"""Nevada case issue parsing. Not exposed in the front end or on the case view endpoint, but present in some results on the case search endpoint."""

from pydantic import BaseModel, ConfigDict, Field


class NevadaCaseIssueSubType(BaseModel):
    id: int = Field(validation_alias="caseIssueSubTypeID")
    name: str = Field(validation_alias="caseIssueSubTypeName")
    issue_type_id: int = Field(validation_alias="caseIssueTypeID")
    issue_type_name: str = Field(validation_alias="caseIssueTypeName")

    model_config = ConfigDict(extra="forbid")


class NevadaCaseIssue(BaseModel):
    issue_id: int = Field(validation_alias="caseIssueID")
    subtypes: list[NevadaCaseIssueSubType] = Field(
        validation_alias="caseIssueSubTypes", default_factory=list
    )
    comments: str = Field(validation_alias="caseIssueComments", default="")
