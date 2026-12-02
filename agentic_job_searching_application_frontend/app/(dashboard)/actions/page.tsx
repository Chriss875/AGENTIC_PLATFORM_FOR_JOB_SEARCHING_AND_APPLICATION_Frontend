import ActionsWorkspace from "@/components/actions/actions-workspace";
import { demoActions } from "@/lib/demo-actions";

export default function ActionsPage(){
    return <ActionsWorkspace actions={demoActions} />;

}